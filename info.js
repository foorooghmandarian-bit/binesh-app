// «انتخابِ درمانگر» و «ارتباط با ما» از روی همین فایل ساخته میشن؛ برای عوض کردنشون فقط همین‌جا رو عوض کن.
// The therapists page and the contact page are written from this file. Only facts the owner has published or given himself.
window.AZNO = {
  // photo: an image file in this repo (square, about 400 px); without one the page draws lines of their own for each person.
  // facts: [label, text], as many as there are; for example ['رویکرد', '…'], ['روی چی کار می‌کنه', '…'], ['زبان', '…'], ['جلسه‌ها', 'آنلاین'].
  therapists: [
    {
      id: 'arian-foroughmand', name: 'آرین فروغمند', role: 'روان‌شناس و بنیان‌گذارِ «از نو»', photo: '',
      facts: [
        ['تحصیلات', 'دانش‌آموخته‌ی روان‌شناسی از دانشگاه میلانو-بیکوکا'],
        ['سابقه', 'دو سال تحتِ نظارتِ دکتر آذرخش مکری']
      ]
    }
  ],

  // «ارتباط با ما»: only these two, his wish (27 Dec 2026). The number opens a chat in WhatsApp, so people can leave a message.
  // The tile under them, «با درمانگرهای «از نو» آشنا شو», stands in index.html and leads to the therapists above.
  contact: [
    { name: 'اینستاگرام', note: 'فروغمند', at: '@foorooghmand', url: 'https://www.instagram.com/foorooghmand/' },
    { name: 'واتساپ', note: 'پیام بذار', at: '0902 350 7918', url: 'https://wa.me/989023507918' }
  ]
};
