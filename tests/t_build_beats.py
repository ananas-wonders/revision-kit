#!/usr/bin/env python3
"""q.beat inference in build_course.py (_apply_sections), on a tiny fixture course.

An obvious question gets the right beat, an ambiguous one gets none, and a beat
set by an inline check is never overwritten. No browser or app folder needed.

usage: python tests/t_build_beats.py [ignored app-folder]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_course as bc

NOTES = (
    '<h3 id="s-1-1">1.1 Markets</h3>'
    '<p class="lede">How markets work.</p>'
    '<h4 id="b-1-1-1">Monopoly and market power</h4>'
    '<p>A single firm controls the diamond supply. Market power lets the firm raise the price above cost, a market failure.</p>'
    '<!--check:qc-->'
    '<h4 id="b-1-1-2">Elasticity of demand</h4>'
    '<p>Elasticity measures how far quantity demanded responds when the price changes. Inelastic demand barely responds.</p>'
    '<h4 id="b-1-1-3">Costs of production</h4>'
    '<p>Firms weigh costs when they decide how much to produce and sell at each price.</p>'
)


def course():
    return {
        'notes': {'ch1': NOTES},
        'sections': [{'id': '1-1', 'ch': 'ch1', 'title': 'Markets'}],
        'questions': [
            {'id': 'qc', 'ch': 'ch1', 'sec': '1-1', 'type': 'mcq', 'stem': 'Check', 'o': ['a', 'b'], 'a': 0,
             'beat': 'WRONG-WILL-BE-REPLACED'},
            {'id': 'obvious', 'ch': 'ch1', 'sec': '1-1', 'type': 'mcq',
             'stem': 'One firm controls most diamonds and keeps the price high. This is an example of',
             'o': ['market failure from market power', 'perfect competition'], 'a': 0,
             'why': 'Market power lets a single firm raise the price.'},
            {'id': 'vague', 'ch': 'ch1', 'sec': '1-1', 'type': 'mcq',
             'stem': 'Which statement is correct?', 'o': ['Yes', 'No'], 'a': 0, 'why': 'It is so.'},
            {'id': 'tie', 'ch': 'ch1', 'sec': '1-1', 'type': 'mcq',
             'stem': 'The price', 'o': ['price', 'x'], 'a': 0},
            {'id': 'nosec', 'ch': 'ch1', 'type': 'mcq', 'stem': 'Elasticity of demand', 'o': ['a'], 'a': 0},
        ],
    }


def main():
    c = course()
    # the check placeholder is the only thing that sets beat in the build; qc's pre-set value
    # simulates "already has a beat" and must survive, the placeholder then overwrites it (check wins)
    bc._apply_sections(c)
    q = {x['id']: x for x in c['questions']}
    fails = []
    if q['qc'].get('beat') != 'b-1-1-1':
        fails.append(f"check beat should come from its placeholder position: {q['qc'].get('beat')!r}")
    if q['obvious'].get('beat') != 'b-1-1-1':
        fails.append(f"obvious question should get b-1-1-1: {q['obvious'].get('beat')!r}")
    if 'beat' in q['vague']:
        fails.append(f"vague question must stay unset: {q['vague'].get('beat')!r}")
    if 'beat' in q['tie']:
        fails.append(f"ambiguous question must stay unset: {q['tie'].get('beat')!r}")
    if 'beat' in q['nosec']:
        fails.append("question without sec must stay unset")

    # inference alone never overwrites an existing beat
    texts = [('b-a', 'Alpha', '<p>market power monopoly</p>'), ('b-b', 'Beta', '<p>elasticity demand</p>')]
    qs = [{'id': 'x', 'stem': 'market power monopoly', 'beat': 'b-b'}, {'id': 'y', 'stem': 'elasticity of demand'}]
    a, amb = bc._infer_beats(texts, qs)
    if qs[0]['beat'] != 'b-b':
        fails.append("_infer_beats overwrote an existing q.beat")
    if qs[1].get('beat') != 'b-b' or (a, amb) != (1, 0):
        fails.append(f"_infer_beats counts/assignment wrong: {a},{amb},{qs[1]}")

    # determinism
    c2 = course()
    bc._apply_sections(c2)
    if [x.get('beat') for x in c2['questions']] != [x.get('beat') for x in c['questions']]:
        fails.append("inference is not deterministic")

    if fails:
        print("FAIL")
        for f in fails:
            print(" -", f)
        sys.exit(1)
    print("t_build_beats: ok")


if __name__ == "__main__":
    main()
