// «انتخابِ درمانگر» و «ارتباط با ما» از روی همین فایل ساخته میشن؛ برای عوض کردنشون فقط همین‌جا رو عوض کن.
// The therapists page and the contact page are written from this file. Only facts the owner has published or given himself.
window.AZNO = {
  // photo: an image file in this repo (square, about 400 px); without one the page draws lines of their own for each person.
  // facts: [label, text], as many as there are; for example ['رویکرد', '…'], ['روی چی کار می‌کنه', '…'], ['زبان', '…'], ['جلسه‌ها', 'آنلاین'].
  // choose: may people pick their therapist? Not for now (his wish, 30 Dec 2026): Foroughmand reads the forms and chooses. true brings the cards back, where people pick «کار با درمانگر».
  choose: false,
  therapists: [
    {
      id: 'arian-foroughmand', name: 'آرین فروغمند', role: 'روان‌شناس و بنیان‌گذارِ «از نو»', photo: '',
      facts: [
        ['تحصیلات', 'دانش‌آموخته‌ی روان‌شناسی از دانشگاه میلانو-بیکوکا'],
        ['سابقه', 'دو سال، تحتِ نظارتِ دکتر آذرخش مکری']
      ]
    }
  ],

  // «ارتباط با ما»: only these two, his wish (27 Dec 2026). The number opens a chat in WhatsApp, so people can leave a message; the forms for a therapist go to the same number (30 Dec 2026).
  contact: [
    { icon: 'camera', name: 'اینستاگرامِ فروغمند', at: '@foorooghmand', url: 'https://www.instagram.com/foorooghmand/' },
    { icon: 'bubble', name: 'واتساپ', at: '0902 350 7918', url: 'https://wa.me/989023507918' }
  ],
  // the line under them (his wish and his address, 27 Dec 2026): problems with the site, questions and comments go to this e-mail address.
  help: { text: 'اگه توی استفاده از سایت به مشکلی خوردی، یا سوال و نظری داشتی، از طریقِ ایمیل بهمون خبر بده:', mail: 'Azno.psy@gmail.com' }
};
