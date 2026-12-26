"""The sample course's opening pictures, one per section. After editing, run this file to write them into
assets/template/course/course.js (figures are renumbered). tests/t_pictokit.py checks that the two agree."""
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / 'scripts'))
import pictokit as pic  # noqa: E402
from figkit import figure  # noqa: E402

COURSE = KIT / 'assets/template/course/course.js'
PICTURES = {
    '1-1': ('Every decision has these two halves. The table puts one down the side and the other across the top.', lambda: pic.versus(
        'Alternatives are chosen; states of nature are not',
        dict(icon='storefront', head='You choose this', body='Kiosk, coffee cart or nothing: the alternatives', tone='a'),
        dict(icon='users-three', head='Nobody chooses this', body='Strong or weak demand: the states of nature', tone='br'))),
    '1-2': ('Same table, three ways to read a row.', lambda: pic.flow('Optimist, realist and pessimist each look at a different part of the row', [
        ('smiley', 'Optimist', 'Looks at the best payoff', 'g'),
        ('smiley-meh', 'Realist', 'Looks at the average', ''),
        ('smiley-sad', 'Pessimist', 'Looks at the worst payoff', 'r')], arrows=False)),
    '2-1': ('The kiosk’s two outcomes, each weighed by how likely it is.', lambda: pic.balance(
        'The kiosk: a likely loss weighs less than a big possible gain',
        dict(icons=['coins', 'coins'], num='+£60k', head='Strong demand', body='0.4 × £150k', tone='g'),
        dict(icons=['user-minus'], num='−£30k', head='Weak demand', body='0.6 × £50k lost', tone='r'),
        tilt=-.6, verdict='Expected monetary value: 60 − 30 = £30k')),
    '2-2': ('The gap between the two is the most any forecast could be worth: <b>£30k</b>.', lambda: pic.change(
        'A perfect forecast raises the average result from £30k to £60k',
        dict(icon='question', num='£30k', head='Deciding in the dark', body='One option for every state'),
        dict(icon='eye', num='£60k', head='Knowing in advance', body='The best option each time', tone='g'),
        'a perfect forecast')),
    '3-1': ('Where the £4.00 goes. Break-even is the month’s last cup that still pays for fixed costs.', lambda: pic.flow('A £4.00 cup leaves £2.50 towards fixed costs', [
        ('coffee', 'Sell a cup', '£4.00 comes in', ''),
        ('shopping-bag', 'Make the cup', '£1.50 goes on beans, milk and the cup', 'r'),
        ('hand-coins', 'Keep the rest', '£2.50 is the contribution', 'a'),
        ('house-line', 'Pay the bills', 'It goes to the £12,000 of fixed costs first, then to profit', 'g')])),
    '3-2': ('How far off each week was, ignoring direction. The mean absolute deviation is the average height: <b>27.5 cups</b>.', lambda: pic.piles(
        'Absolute forecast errors of 10, 40, 20 and 40 cups', [('Week 1', 10), ('Week 2', 40), ('Week 3', 20), ('Week 4', 40)],
        5, '5 cups', 'Cups the forecast missed by')),
}


def html(sid):
    cap, fn = PICTURES[sid]
    wide, phone = fn()
    return figure(wide, 'Figure', cap, phone)


def write():
    src = COURSE.read_text(encoding='utf-8')
    src = re.sub(r'(?m)^<figure class="fig has-n">(?:(?!</figure>).)*class="pic-t.*?</figure>\n', '', src)
    for sid in PICTURES:
        m = re.search(rf'id="s-{sid}".*?class="lede">.*?</p>\n', src, re.S)
        src = src[:m.end()] + html(sid) + '\n' + src[m.end():]
    parts = re.split(r'(<h3 id="s-(\d+)-)', src)
    out, n, ch = [parts[0]], 0, None
    for i in range(1, len(parts), 3):
        if parts[i + 1] != ch: ch, n = parts[i + 1], 0

        def number(_):
            nonlocal n
            n += 1
            return f'<span class="fn">Figure {ch}.{n}</span>'
        out += [parts[i], re.sub(r'<span class="fn">Figure[^<]*</span>', number, parts[i + 2])]
    COURSE.write_text(''.join(out), encoding='utf-8')


if __name__ == '__main__':
    write()
    print('written', len(PICTURES), 'pictures')
