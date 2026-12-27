// Reads model/shelf/*.txt: what the books of the owner's library say, in the service's own words.
//   # a remark
//   @ id | shelf | trust | title | author(s)     trust: a = research or established clinical practice, b = a clinician's or researcher's own method, c = an author's view
//   ? what kind of stories this book is for
//   - when it fits | the idea | what helps | exercises it leads to, or - | a word that stands in the book (the note can be found again there)
import fs from 'node:fs';

// the shelves, named the way the model reads them
export const SHELVES = {
  rel: 'couples', date: 'meeting someone, choosing a partner', sex: 'sex and desire', talk: 'talking and listening', fam: 'family, parents, children', harm: 'control, contempt, manipulation, fear', trauma: 'old wounds',
  emo: 'feelings', anx: 'anxiety, worry, shame in front of others', mood: 'low mood, loneliness, what does people good', self: 'how one treats oneself', sleep: 'sleep and body', work: 'work, stress, burnout', change: 'habits and change',
  dec: 'decisions and errors of thinking', loss: 'loss and separation', meaning: 'meaning', care: 'getting help', deep: 'the clinical look underneath',
};
const LONG = { when: 100, idea: 280, help: 200 };

export function readShelf(dir) {
  const books = [], wrong = [];
  for (const f of fs.readdirSync(dir).filter((n) => n.endsWith('.txt')).sort()) {
    let cur = null;
    fs.readFileSync(dir + '/' + f, 'utf8').split('\n').forEach((l, i) => {
      const at = f + ':' + (i + 1), p = l.slice(1).split('|').map((x) => x.trim());
      if (!l.trim() || l[0] === '#') return;
      if (l[0] === '@') {
        const [id, g, t, title, who] = p; cur = { id, g, t, title, who, fits: '', notes: [] }; books.push(cur);
        if (p.length !== 5 || p.some((x) => !x)) wrong.push(at + ' a book needs id | shelf | trust | title | author');
        else if (!/^[a-z][a-z0-9]*$/.test(id) || books.filter((b) => b.id === id).length > 1) wrong.push(at + ' bad or double id ' + id);
        else if (!SHELVES[g] || !'abc'.includes(t)) wrong.push(at + ' unknown shelf or trust');
      } else if (!cur) wrong.push(at + ' stands before the first book');
      else if (l[0] === '?') cur.fits = l.slice(1).trim();
      else if (l[0] === '-') {
        const [when, idea, help, tech, word] = p;
        if (p.length !== 5 || p.some((x) => !x)) return wrong.push(at + ' a note needs five parts');
        if (when.length > LONG.when || idea.length > LONG.idea || help.length > LONG.help) wrong.push(at + ' is too long');
        if (/\d\s*%|٪/.test(l)) wrong.push(at + ' has a percentage; numbers belong into model/evidence.mjs');
        cur.notes.push({ when, idea, help, tech: tech === '-' ? [] : tech.split(',').map((x) => x.trim()), word });
      } else wrong.push(at + ' starts with none of # @ ? -');
    });
  }
  for (const b of books) if (!b.fits || !b.notes.length) wrong.push(b.id + ' has no "?" line or no note');
  return { books, wrong };
}
