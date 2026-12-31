# whiteboard-ideas

Design notes from an online whiteboard for maths lessons: sync, saving, typing formulas and reading handwriting.

I built the board for one-to-one lessons, on top of [tldraw](https://tldraw.dev). Its code is closed, because it is a live service with students' work in it. These are the ideas that turned out to be worth keeping, and a small runnable model of the sync protocol.

## 1. Sync: a journal of records, not a CRDT

Every shape is one row with a number. The server gives out the numbers under a lock, so their order is the order of commits, and "everything after number N" never misses a change.

- **Conflict:** the last committed version of a shape wins as a whole. For two people at one board this is enough.
- **Repeat:** every operation has an id. If the answer was lost and the client sends it again, the server returns the old number and changes nothing.
- **Pages:** a page of changes never splits one operation. Otherwise the cursor jumps over its second half.
- **Clearing the board** starts a new epoch. A tab that was offline cannot bring the erased drawing back.
- **What is not synced:** camera, selection, current tool. Everyone looks where they want.

Why not Yjs: the editor already has its own store. A second state system beside it means a second undo history, snapshots and compaction, and a lesson for two gains nothing from that.

[sync_journal.py](sync_journal.py) is this protocol in about 80 lines of Python and SQLite, with [tests](test_sync_journal.py).

## 2. Never lie about "Saved"

- A change goes to the local draft first and to the network second. The server's answer must not remove a draft that has not reached the disk yet.
- "Saved" appears only when pictures have been uploaded too.
- When browser storage is full, say so and keep the data in memory. Do not drop the queue silently.
- An upload that finishes after the board was cleared belongs to the old epoch and is thrown away.

## 3. Undo is personal

Undo reverts only your own actions. Changes from the other person are applied as remote ones and never enter your history. Otherwise a student who presses Undo erases the teacher's line.

## 4. Typing fractions like on paper

When someone types `/`, the program must decide what goes into the numerator. These rules matched what people expect in school maths:

| Typed | Numerator |
|---|---|
| `2x/` | `2x`, all factors written together |
| `(a+b)/` | `a+b`, the outer brackets disappear |
| `a+b/` | only `b` |
| `x=-2/` | `-2`, a sign after `=` belongs to the number |
| `x-2/` | only `2`, here the minus is an operation |

For `^` the base is only the last letter: `2x^2` is 2 times x squared. A sign after a numeric exponent leaves it: `x^2+1`. After a letter it stays: `2^{x+1}`.

## 5. Count messages before choosing a free plan

A hosted realtime service usually bills one message for sending and one for every receiver. Six people at a board cost three times more per action than two. Cursors cost far more than drawing: in my estimate for 100 hours of lessons, about 1.5 million cursor messages against 0.14 million for the drawing itself. Send cursors only while they move, and lower the rate as people join.

## 6. Speed

- Ask the database only for the page that you send. An early version read and parsed the whole remaining tail for every page: 1000 rows instead of 100.
- Load rare heavy parts, such as PDF export, only when they are used.
- Reserve the place of a pasted picture before decoding it. Otherwise pictures pasted quickly land in random order.
- A stroke of about 55 points took 2 KB as JSON. Know this number before you promise unlimited boards.

## 7. Reading handwriting

A cloud model sometimes "improves" what it reads and solves the equation instead of copying it. See [handwritten-math-ocr-bench](https://github.com/dimaetoeto/handwritten-math-ocr-bench) for measurements.

## Try the sync model

Python 3.10 or newer, no packages:

```bash
python3 -m unittest -v test_sync_journal
```

## Licence

Code and text: [MIT](LICENSE). The notes come from my project documents, and AI agents (Claude Code and Codex) wrote much of the code and helped with the text. Not affiliated with tldraw.

## По-русски

Идеи из моей онлайн-доски для уроков математики: синхронизация, честное «Сохранено», личная отмена, ввод дробей, подсчёт сообщений и скорость. Код самой доски закрыт, потому что в ней живут работы учеников.
