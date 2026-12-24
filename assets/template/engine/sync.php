<?php
/* --------------------------------------------------------------------------
   Revision app — progress sync (optional)

   Works on any PHP host. No database.
   Each sync code gets one JSON file in ./sync-data/, named by a hash of
   course id + code, so codes are never stored in plain text.

   POST {c: courseId, k: code, data: progress, now?: clientMs}
     → merges the incoming progress with what's stored and returns
       {data: merged, rev: n, serverTime: ms}. Merging is per question by
       timestamp, so two devices can never wipe each other out.
       Returns 404 {error:"unknown"} if the code does not exist.
   POST {c, k, mode: "join", now?: clientMs}            (no data)
     → {data, rev, serverTime} if the code exists, 404 {error:"unknown"} if not.
   POST {c, k, mode: "create", data, now?: clientMs}
     → stores a new code; 409 if that code is already taken.
   -------------------------------------------------------------------------- */

const MAX_BYTES   = 2097152;        // 2 MB per request
const MAX_RECORDS = 20000;          // max question records per store
const CLOCK_SKEW_MS = 300000;       // clamp incoming timestamps to +5 minutes
const RL_WINDOW   = 60;             // per-IP rate-limit window (seconds)
const RL_MAX      = 30;             // max unknown-code attempts per IP per window
const DIR         = __DIR__ . '/sync-data';

function sync_resp($code, $payload) {
  return [$code, json_encode($payload, JSON_UNESCAPED_UNICODE)];
}

function sync_fail($code, $msg) {
  http_response_code($code);
  echo json_encode(['error' => $msg]);
  exit;
}

function sync_server_ms() {
  return (int)round(microtime(true) * 1000);
}

function ensure_sync_dir($dir) {
  if (!is_dir($dir)) {
    @mkdir($dir, 0755, true);
  }
  $ht = $dir . '/.htaccess';
  $want = "<IfModule mod_authz_core.c>\n  Require all denied\n</IfModule>\n<IfModule !mod_authz_core.c>\n  Deny from all\n</IfModule>\n";
  if (!is_file($ht) || @file_get_contents($ht) === "Require all denied\nDeny from all\n") {
    @file_put_contents($ht, $want);
  }
  if (!is_file($dir . '/index.html')) {
    @file_put_contents($dir . '/index.html', '');
  }
}

/* Record an unknown-code attempt for $ip; returns true if rate-limited (> RL_MAX in RL_WINDOW). */
function check_unknown_rate($dir, $ip) {
  $rlFile = $dir . '/.ratelimit.json';
  $fh = @fopen($rlFile, 'c+');
  if (!$fh) return false;
  flock($fh, LOCK_EX);
  $raw = stream_get_contents($fh);
  $map = $raw ? json_decode($raw, true) : [];
  if (!is_array($map)) $map = [];
  $now = time();
  $cutoff = $now - RL_WINDOW;
  foreach ($map as $k => $ts) {
    if (!is_array($ts)) { unset($map[$k]); continue; }
    $kept = array_values(array_filter($ts, function($t) use ($cutoff) {
      return is_int($t) && $t > $cutoff;
    }));
    if (!$kept) unset($map[$k]);
    else $map[$k] = $kept;
  }
  $key = substr(hash('sha256', (string)$ip), 0, 16);
  $list = $map[$key] ?? [];
  $list[] = $now;
  if (count($list) > RL_MAX + 1) $list = array_slice($list, -(RL_MAX + 1));
  $map[$key] = $list;
  if (count($map) > 500) $map = array_slice($map, -500, null, true);
  ftruncate($fh, 0);
  rewind($fh);
  fwrite($fh, json_encode($map));
  fflush($fh);
  flock($fh, LOCK_UN);
  fclose($fh);
  return count($list) > RL_MAX;
}

function unknown_code_resp($dir, $ip) {
  if (check_unknown_rate($dir, $ip)) {
    return sync_resp(429, ['error' => 'Too many requests']);
  }
  return sync_resp(404, ['error' => 'unknown']);
}

function clamp_ts($v, $maxTs) {
  if (!is_numeric($v)) return 0;
  $n = (float)$v;
  if (!is_finite($n) || $n <= 0) return 0;
  if ($n > $maxTs) return $maxTs;
  return ($n <= PHP_INT_MAX && floor($n) == $n) ? (int)$n : $n;
}

function clamp_progress($d, $maxTs) {
  if (!is_array($d)) return [];
  if (isset($d['resetAt'])) $d['resetAt'] = clamp_ts($d['resetAt'], $maxTs);
  if (isset($d['mreset'])) $d['mreset'] = clamp_ts($d['mreset'], $maxTs);
  if (isset($d['q']) && is_array($d['q'])) {
    foreach ($d['q'] as $k => $rec) {
      if (!is_array($rec)) { unset($d['q'][$k]); continue; }
      if (isset($rec['t'])) $rec['t'] = clamp_ts($rec['t'], $maxTs);
      if (array_key_exists('ft', $rec) && $rec['ft'] !== null) $rec['ft'] = clamp_ts($rec['ft'], $maxTs);
      $d['q'][$k] = $rec;
    }
  }
  if (isset($d['cards']) && is_array($d['cards'])) {
    foreach ($d['cards'] as $k => $rec) {
      if (!is_array($rec)) { unset($d['cards'][$k]); continue; }
      if (isset($rec['t'])) $rec['t'] = clamp_ts($rec['t'], $maxTs);
      $d['cards'][$k] = $rec;
    }
  }
  if (isset($d['seen']) && is_array($d['seen'])) {
    foreach ($d['seen'] as $k => $ts) {
      $d['seen'][$k] = clamp_ts($ts, $maxTs);
    }
  }
  if (isset($d['mocks']) && is_array($d['mocks'])) {
    foreach ($d['mocks'] as $k => $m) {
      if (!is_array($m)) { unset($d['mocks'][$k]); continue; }
      if (isset($m['at'])) $m['at'] = clamp_ts($m['at'], $maxTs);
      $d['mocks'][$k] = $m;
    }
  }
  return $d;
}

/* ---- merge (mirror of Sync.merge in app.js) ---- */
function newer($x, $y) {
  if (!is_array($x)) return $y;
  if (!is_array($y)) return $x;
  return (($x['t'] ?? 0) >= ($y['t'] ?? 0)) ? $x : $y;
}

function merge_progress($a, $b) {
  $resetAt = max((float)($a['resetAt'] ?? 0), (float)($b['resetAt'] ?? 0));
  $mreset  = max((float)($a['mreset'] ?? 0), (float)($b['mreset'] ?? 0));
  $out = ['v' => 1, 'q' => [], 'cards' => [], 'seen' => [], 'mocks' => [], 'resetAt' => $resetAt, 'mreset' => $mreset];
  $migr = max((int)($a['migr'] ?? 0), (int)($b['migr'] ?? 0));
  $sess = max((int)($a['sess'] ?? 0), (int)($b['sess'] ?? 0));
  if ($migr > 0) $out['migr'] = $migr;
  if ($sess > 0) $out['sess'] = $sess;

  $qa = is_array($a['q'] ?? null) ? $a['q'] : [];
  $qb = is_array($b['q'] ?? null) ? $b['q'] : [];
  foreach (array_unique(array_merge(array_keys($qa), array_keys($qb))) as $k) {
    $x = $qa[$k] ?? null;
    $y = $qb[$k] ?? null;
    $r = newer($x, $y);
    if (!is_array($r)) continue;
    $fx = is_array($x) ? ($x['ft'] ?? 0) : 0;
    $fy = is_array($y) ? ($y['ft'] ?? 0) : 0;
    $fs = $fx >= $fy ? $x : $y;
    if (is_array($fs) && isset($fs['ft'])) {
      $r['f'] = $fs['f'] ?? 0;
      $r['ft'] = $fs['ft'];
    }
    if (($r['t'] ?? 0) < $resetAt && ($r['ft'] ?? 0) < $resetAt) continue;
    $out['q'][$k] = $r;
  }

  $ca = is_array($a['cards'] ?? null) ? $a['cards'] : [];
  $cb = is_array($b['cards'] ?? null) ? $b['cards'] : [];
  foreach (array_unique(array_merge(array_keys($ca), array_keys($cb))) as $k) {
    $r = newer($ca[$k] ?? null, $cb[$k] ?? null);
    if (is_array($r) && ($r['t'] ?? 0) >= $resetAt) $out['cards'][$k] = $r;
  }

  /* plan 09 B4: section "seen" marks merge by key, the larger timestamp wins; a reset drops older marks */
  $sa = is_array($a['seen'] ?? null) ? $a['seen'] : [];
  $sb = is_array($b['seen'] ?? null) ? $b['seen'] : [];
  foreach (array_unique(array_merge(array_keys($sa), array_keys($sb))) as $k) {
    $v = max((float)($sa[$k] ?? 0), (float)($sb[$k] ?? 0));
    if ($v > 0 && $v >= $resetAt) $out['seen'][$k] = $v;
  }

  $ms = [];
  foreach (array_merge(is_array($a['mocks'] ?? null) ? $a['mocks'] : [], is_array($b['mocks'] ?? null) ? $b['mocks'] : []) as $m) {
    if (is_array($m) && isset($m['id']) && is_scalar($m['id']) && ($m['at'] ?? 0) >= $resetAt && ($m['at'] ?? 0) >= $mreset) {
      $ms[(string)$m['id']] = $m;
    }
  }
  usort($ms, function($x, $y) { return ($x['at'] ?? 0) <=> ($y['at'] ?? 0); });
  $out['mocks'] = array_slice(array_values($ms), -60);
  return $out;
}

function finalize_empty_maps($out) {
  if (empty($out['q'])) $out['q'] = new stdClass();       // keep {} not [] in JSON
  if (empty($out['cards'])) $out['cards'] = new stdClass();
  if (empty($out['seen'])) $out['seen'] = new stdClass();
  return $out;
}

function sync_process($in, $ip = '0.0.0.0', $dir = DIR) {
  $course = isset($in['c']) && is_scalar($in['c']) ? (string)$in['c'] : '';
  $codeRaw = isset($in['k']) && is_scalar($in['k']) ? (string)$in['k'] : '';
  $code   = strtoupper(preg_replace('/[^A-Za-z0-9]/', '', $codeRaw));
  if (!preg_match('/^[a-z0-9_-]{1,40}$/i', $course)) return sync_resp(400, ['error' => 'Bad course id']);
  if (strlen($code) < 12 || strlen($code) > 24) return sync_resp(400, ['error' => 'Bad code']);
  $mode = isset($in['mode']) && is_scalar($in['mode']) ? (string)$in['mode'] : 'sync';
  if (!in_array($mode, ['sync', 'join', 'create'], true)) return sync_resp(400, ['error' => 'Bad mode']);
  $data = isset($in['data']) && is_array($in['data']) ? $in['data'] : null;
  if ($data === null && $mode !== 'join') return sync_resp(400, ['error' => 'No data']);
  if ($data !== null && is_array($data['q'] ?? null) && count($data['q']) > MAX_RECORDS) {
    return sync_resp(413, ['error' => 'Too many records']);
  }

  ensure_sync_dir($dir);
  $file = $dir . '/' . hash('sha256', $course . '|' . $code) . '.json';
  $lockFile = $file . '.lock';

  if ($mode === 'join') {
    if (!is_file($file) || filesize($file) === 0) {
      return unknown_code_resp($dir, $ip);
    }
    $lh = @fopen($lockFile, 'c+');
    if ($lh) flock($lh, LOCK_SH);
    $stored = is_file($file) ? @file_get_contents($file) : '';
    if ($lh) { flock($lh, LOCK_UN); fclose($lh); }
    $cur = $stored ? json_decode($stored, true) : null;
    if (!is_array($cur) || !isset($cur['data']) || !is_array($cur['data'])) {
      return unknown_code_resp($dir, $ip);
    }
    return sync_resp(200, [
      'rev' => (int)($cur['rev'] ?? 0),
      'data' => finalize_empty_maps($cur['data']),
      'serverTime' => sync_server_ms()
    ]);
  }

  if ($mode === 'sync' && (!is_file($file) || filesize($file) === 0)) {
    return unknown_code_resp($dir, $ip);
  }

  $lh = @fopen($lockFile, 'c+');
  if (!$lh) return sync_resp(500, ['error' => 'Storage not writable']);
  flock($lh, LOCK_EX);

  $unlock = function() use ($lh) {
    flock($lh, LOCK_UN);
    fclose($lh);
  };

  $exists = is_file($file) && filesize($file) > 0;
  if ($mode === 'create') {
    if ($exists) {
      $unlock();
      return sync_resp(409, ['error' => 'taken']);
    }
    $cur = null;
  } else {
    if (!$exists) {
      $unlock();
      return unknown_code_resp($dir, $ip);
    }
    $stored = @file_get_contents($file);
    $cur = $stored ? json_decode($stored, true) : null;
    if (!is_array($cur) || !isset($cur['data'])) {
      $unlock();
      return unknown_code_resp($dir, $ip);
    }
  }

  $serverNow = sync_server_ms();
  $clamped = clamp_progress($data, $serverNow + CLOCK_SKEW_MS);
  $rev = is_array($cur) ? (int)($cur['rev'] ?? 0) : 0;
  $merged = merge_progress(is_array($cur) ? ($cur['data'] ?? []) : [], $clamped);
  if (count($merged['q']) > MAX_RECORDS) {
    $unlock();
    return sync_resp(413, ['error' => 'Too many records']);
  }
  $merged = finalize_empty_maps($merged);
  $rev++;

  $payload = ['rev' => $rev, 'at' => time(), 'data' => $merged];
  $resp = ['rev' => $rev, 'data' => $merged, 'serverTime' => $serverNow];
  try {
    $storeJson = json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR);
    $outJson = json_encode($resp, JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR);
  } catch (Throwable $e) {
    $unlock();
    return sync_resp(500, ['error' => 'Encode failed']);
  }

  $tmp = $file . '.tmp.' . getmypid();
  $tf = @fopen($tmp, 'wb');
  if (!$tf) {
    $unlock();
    return sync_resp(500, ['error' => 'Storage not writable']);
  }
  $written = fwrite($tf, $storeJson);
  $flushed = fflush($tf);
  fclose($tf);
  if ($written !== strlen($storeJson) || !$flushed || !@rename($tmp, $file)) {
    @unlink($tmp);
    $unlock();
    return sync_resp(500, ['error' => 'Write failed']);
  }

  $unlock();
  return [200, $outJson];
}

if (!defined('SYNC_NO_RUN')) {
  header('Content-Type: application/json; charset=utf-8');
  header('Cache-Control: no-store');
  header('X-Content-Type-Options: nosniff');
  if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') sync_fail(405, 'POST only');
  $raw = file_get_contents('php://input', false, null, 0, MAX_BYTES + 1);
  if ($raw === false || strlen($raw) > MAX_BYTES) sync_fail(413, 'Too large');
  $in = json_decode($raw, true);
  if (!is_array($in)) sync_fail(400, 'Bad JSON');
  $ip = (string)($_SERVER['REMOTE_ADDR'] ?? '0.0.0.0');
  [$code, $body] = sync_process($in, $ip, DIR);
  http_response_code($code);
  echo $body;
}
