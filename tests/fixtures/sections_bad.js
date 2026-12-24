/* One case per section rule (see references/course-schema.md). */
window.COURSE = {
 "id": "fixture101",
 "code": "FIXTURE101",
 "title": "Section rules fixture",
 "chapters": [
  {
   "id": "ch1",
   "n": "1",
   "title": "One chapter"
  }
 ],
 "sections": [
  {
   "id": "1-1",
   "ch": "ch1",
   "title": "One one",
   "beats": [
    {
     "id": "b-1-1-1",
     "title": "Beat"
    }
   ],
   "checks": [
    "q-a",
    "q-a",
    "q-b"
   ]
  },
  {
   "id": "1-2",
   "ch": "ch1",
   "title": "One two"
  },
  {
   "id": "1-3",
   "ch": "ch1",
   "title": "One three",
   "checks": [
    "q-c1",
    "q-c2",
    "q-c3",
    "q-c4",
    "q-c5",
    "q-c6"
   ]
  },
  {
   "id": "1-4",
   "ch": "ch1",
   "title": "One four",
   "checks": [
    "q-nope"
   ]
  },
  {
   "id": "1-5",
   "ch": "ch1",
   "title": "One five",
   "beats": [
    {
     "id": "b-1-5-1",
     "title": "A"
    },
    {
     "id": "b-1-5-1",
     "title": "B"
    },
    {
     "id": "beat-two",
     "title": "C"
    }
   ]
  },
  {
   "id": "1-6",
   "ch": "ch1",
   "title": "One six",
   "beats": [
    {
     "title": "No id"
    }
   ]
  },
  {
   "id": "1-7",
   "ch": "ch1",
   "title": "One seven",
   "checks": [
    "q-g1"
   ]
  },
  {
   "id": "1-8",
   "ch": "ch1",
   "title": "One eight",
   "checks": [
    "q-h1"
   ]
  },
  {
   "id": "1-9",
   "ch": "ch1",
   "title": "One nine",
   "checks": [
    "q-i1"
   ]
  },
  {
   "id": "1-10",
   "ch": "ch1",
   "title": "One ten",
   "checks": [
    "q-j1"
   ]
  },
  {
   "id": "1-11",
   "ch": "ch1",
   "title": "One eleven",
   "checks": [
    "q-k1"
   ]
  },
  {
   "id": "1-12",
   "ch": "ch1",
   "title": "One twelve",
   "checks": [
    "q-l1"
   ]
  },
  {
   "id": "1-13",
   "ch": "ch1",
   "title": "One thirteen",
   "checks": [
    "q-m1"
   ]
  },
  {
   "id": "1-14",
   "ch": "ch1",
   "title": "One fourteen",
   "checks": [
    "q-n1"
   ]
  },
  {
   "id": "1-15",
   "ch": "ch1",
   "title": "One fifteen",
   "checks": [
    "q-o1"
   ]
  },
  {
   "id": "1-16",
   "ch": "ch1",
   "title": "One sixteen",
   "checks": [
    "q-p1"
   ]
  },
  {
   "id": "1-17",
   "ch": "ch1",
   "title": "One seventeen",
   "checks": [
    "q-q1"
   ]
  },
  {
   "id": "1-18",
   "ch": "ch1",
   "title": "One eighteen"
  },
  {
   "id": "1-19",
   "ch": "ch1",
   "title": "One nineteen",
   "checks": [
    "q-r1"
   ]
  },
  {
   "id": "1-20",
   "ch": "ch1",
   "title": "One twenty"
  },
  {
   "id": "1-21",
   "ch": "ch1",
   "title": "One twenty-one",
   "beats": [
    {
     "id": "b-1-21-1",
     "title": "Beat b-1-21-1"
    }
   ],
   "checks": [
    "q-num1",
    "q-num2"
   ]
  }
 ],
 "notes": {
  "ch1": "<h3 id=\"s-1-1\">One one</h3>\n<p>A short intro.</p><p>More prose.</p>\n<h3 id=\"s-1-2\">One two</h3>\n<p>This section has a question but no checks.</p>\n<h3 id=\"s-1-3\">One three</h3>\n<p>Too many checks.</p><p>One line.</p><div class=\"qcheck\" data-q=\"q-c1\"></div><p>One line.</p><div class=\"qcheck\" data-q=\"q-c2\"></div><p>One line.</p><div class=\"qcheck\" data-q=\"q-c3\"></div><p>One line.</p><div class=\"qcheck\" data-q=\"q-c4\"></div><p>One line.</p><div class=\"qcheck\" data-q=\"q-c5\"></div><p>One line.</p><div class=\"qcheck\" data-q=\"q-c6\"></div>\n<h3 id=\"s-1-4\">One four</h3>\n<p>A check that does not exist.</p>\n<h3 id=\"s-1-5\">One five</h3>\n<h4 id=\"b-1-5-1\">Beat b-1-5-1</h4><p>Duplicate and badly named beats.</p>\n<h3 id=\"s-1-6\">One six</h3>\n<h4 id=\"b-1-6-1\">Beat b-1-6-1</h4><p>A beat entry with no id.</p>\n<h3 id=\"s-1-7\">One seven</h3>\n<p class=\"lede\">Long prose kept inside short beats.</p>\n<h4 id=\"b-1-7-1\">Beat b-1-7-1</h4><p>The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good</p>\n<h4 id=\"b-1-7-2\">Beat b-1-7-2</h4><p>The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good</p>\n<h4 id=\"b-1-7-3\">Beat b-1-7-3</h4><p>The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good</p><div class=\"qcheck\" data-q=\"q-g1\"></div>\n<h3 id=\"s-1-8\">One eight</h3>\n<p class=\"lede\">One beat runs over the soft limit.</p>\n<h4 id=\"b-1-8-1\">Beat b-1-8-1</h4><p>The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when demand grows and</p><div class=\"qcheck\" data-q=\"q-h1\"></div>\n<h3 id=\"s-1-9\">One nine</h3>\n<p>Two figures in a row.</p><figure><svg viewBox=\"0 0 1 1\"></svg></figure><figure><svg viewBox=\"0 0 1 1\"></svg></figure><p>After them.</p><div class=\"qcheck\" data-q=\"q-i1\"></div>\n<h3 id=\"s-1-10\">One ten</h3>\n<p class=\"lede\">A table and a figure share one beat.</p>\n<h4 id=\"b-1-10-1\">Beat b-1-10-1</h4><figure><svg viewBox=\"0 0 1 1\"></svg></figure><table><tr><td>One</td></tr></table><p>Text after.</p><div class=\"qcheck\" data-q=\"q-j1\"></div>\n<h3 id=\"s-1-11\">One eleven</h3>\n<p>Coverage of the chapter is listed here.</p><div class=\"qcheck\" data-q=\"q-k1\"></div>\n<h3 id=\"s-1-12\">One twelve</h3>\n<p>Slides 4–9 are the source for this section.</p><div class=\"qcheck\" data-q=\"q-l1\"></div>\n<h3 id=\"s-1-13\">One thirteen</h3>\n<p class=\"lede\">The price of a good rises when demand grows and supply stays the same because buyers compete for scarce units and sellers answer the signal The price of a good rises when</p><div class=\"qcheck\" data-q=\"q-m1\"></div>\n<h3 id=\"s-1-14\">One fourteen</h3>\n<div class=\"callout\"><p>A placeholder dropped inside a callout.</p><div class=\"qcheck\" data-q=\"q-n1\"></div></div>\n<h3 id=\"s-1-15\">One fifteen</h3>\n<p>Session 5 minutes (Dr. Example).</p><div class=\"qcheck\" data-q=\"q-o1\"></div>\n<h3 id=\"s-1-16\">One sixteen</h3>\n<p>Slide coverage is listed here.</p><div class=\"qcheck\" data-q=\"q-p1\"></div>\n<h3 id=\"s-1-17\">One seventeen</h3>\n<p>From Omar's session notes.</p><div class=\"qcheck\" data-q=\"q-q1\"></div>\n<h3 id=\"s-1-18\">One eighteen</h3>\n<h4>Beat without an id</h4>\n<p>Short prose.</p>\n<h3 id=\"s-1-19\">One nineteen</h3>\n<p>A paragraph before the comment.</p>\n<!-- an ordinary comment -->\n<div class=\"qcheck\" data-q=\"q-r1\"></div>\n<!--check:q-x-->\n<p>Tail prose.</p>\n<h3 id=\"s-1-20\">One twenty</h3>\n<p class=\"lede\">Short.</p>\n<p>walk road tree light stone river field window paper table walk road tree light stone river field window paper table walk road tree light stone river field window paper table walk road tree light stone river field window paper table walk road tree light stone river field window paper table walk road tree light stone river field window paper table walk road tree light stone river field window paper table walk road tree light stone river field window paper table walk road tree light stone river field window paper table walk road</p>\n<h3 id=\"s-1-21\">One twenty-one</h3>\n<h4 id=\"b-1-21-1\">Beat b-1-21-1</h4><p>The tally comes out at 2,040 units.</p><table><tr><th>Item</th><th>Units</th></tr><tr><td>Stock</td><td>12</td></tr></table><div class=\"qcheck\" data-q=\"q-num1\"></div><p>A second check, with no number above it.</p><div class=\"qcheck\" data-q=\"q-num2\"></div>"
 },
 "cards": [
  {
   "id": "c-nosec",
   "ch": "ch1",
   "front": "No sec",
   "back": "Fails."
  },
  {
   "id": "c-badsec",
   "ch": "ch1",
   "sec": "9-9",
   "front": "Bad sec",
   "back": "Fails."
  }
 ],
 "formulas": {
  "label": "Formulas",
  "items": [
   {
    "id": "f-nosec",
    "name": "No sec",
    "f": "x = 1"
   },
   {
    "id": "f-bad",
    "name": "Unknown sec",
    "f": "y = 2",
    "sec": "9-9"
   }
  ]
 },
 "questions": [
  {
   "id": "q-a",
   "ch": "ch1",
   "sec": "1-1",
   "type": "mcq",
   "stem": "Question q-a.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-b",
   "ch": "ch1",
   "sec": "1-2",
   "type": "mcq",
   "stem": "Question q-b.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-c1",
   "ch": "ch1",
   "sec": "1-3",
   "type": "mcq",
   "stem": "Question q-c1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-c2",
   "ch": "ch1",
   "sec": "1-3",
   "type": "mcq",
   "stem": "Question q-c2.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-c3",
   "ch": "ch1",
   "sec": "1-3",
   "type": "mcq",
   "stem": "Question q-c3.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-c4",
   "ch": "ch1",
   "sec": "1-3",
   "type": "mcq",
   "stem": "Question q-c4.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-c5",
   "ch": "ch1",
   "sec": "1-3",
   "type": "mcq",
   "stem": "Question q-c5.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-c6",
   "ch": "ch1",
   "sec": "1-3",
   "type": "mcq",
   "stem": "Question q-c6.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-g1",
   "ch": "ch1",
   "sec": "1-7",
   "type": "mcq",
   "stem": "Question q-g1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-h1",
   "ch": "ch1",
   "sec": "1-8",
   "type": "mcq",
   "stem": "Question q-h1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-i1",
   "ch": "ch1",
   "sec": "1-9",
   "type": "mcq",
   "stem": "Question q-i1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-j1",
   "ch": "ch1",
   "sec": "1-10",
   "type": "mcq",
   "stem": "Question q-j1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-k1",
   "ch": "ch1",
   "sec": "1-11",
   "type": "mcq",
   "stem": "Question q-k1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-l1",
   "ch": "ch1",
   "sec": "1-12",
   "type": "mcq",
   "stem": "Question q-l1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-m1",
   "ch": "ch1",
   "sec": "1-13",
   "type": "mcq",
   "stem": "Question q-m1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-n1",
   "ch": "ch1",
   "sec": "1-14",
   "type": "mcq",
   "stem": "Question q-n1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-o1",
   "ch": "ch1",
   "sec": "1-15",
   "type": "mcq",
   "stem": "Question q-o1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-p1",
   "ch": "ch1",
   "sec": "1-16",
   "type": "mcq",
   "stem": "Question q-p1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-q1",
   "ch": "ch1",
   "sec": "1-17",
   "type": "mcq",
   "stem": "Question q-q1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-r1",
   "ch": "ch1",
   "sec": "1-19",
   "type": "mcq",
   "stem": "Question q-r1.",
   "o": [
    "Yes",
    "No"
   ],
   "a": 0
  },
  {
   "id": "q-num1",
   "ch": "ch1",
   "sec": "1-21",
   "type": "num",
   "origin": "notes",
   "ref": {
    "file": "notes.pdf",
    "page": "3"
   },
   "stem": "What is the tally?",
   "parts": [
    {
     "label": "Tally",
     "a": 2040
    }
   ],
   "work": "Read it from the beat above."
  },
  {
   "id": "q-num2",
   "ch": "ch1",
   "sec": "1-21",
   "type": "num",
   "origin": "notes",
   "ref": {
    "file": "notes.pdf",
    "page": "3"
   },
   "stem": "What is the second tally?",
   "parts": [
    {
     "label": "Tally",
     "a": 777
    }
   ],
   "work": "Not printed above."
  }
 ]
};
