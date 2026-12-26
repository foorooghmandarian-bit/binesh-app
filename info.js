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

  // { name: 'واتساپ', at: '+49 …', url: 'https://wa.me/49…' } or { name: 'تلفن', at: '…', url: 'tel:+49…' } or { name: 'ایمیل', at: '…', url: 'mailto:…' }
  phones: [],

  pages: [
    { name: 'اینستاگرام', note: 'پیجِ اصلی', at: '@foorooghmand', url: 'https://www.instagram.com/foorooghmand/' },
    { name: 'یوتیوب', note: 'ویدیوها', at: '@foorooghmand', url: 'https://www.youtube.com/@foorooghmand' },
    { name: 'تلگرام', note: 'خلاصه‌ی صوتیِ کتاب‌ها', at: '@notbooklmpidcast', url: 'https://t.me/notbooklmpidcast' }
  ],

  // listen: the show on Acast; insta: the podcast's own page, if it has one
  podcasts: [
    { name: 'قوانین رابطه', listen: 'https://shows.acast.com/ravangardoonn', insta: 'https://www.instagram.com/ghavanine_rabete/' },
    { name: 'قوانین پارتنریابی', listen: 'https://shows.acast.com/partneryabi', insta: 'https://www.instagram.com/foorooghmand_/' },
    { name: 'قوانین سکس', listen: 'https://shows.acast.com/sexradio', insta: 'https://www.instagram.com/ghavanine_sex_/' },
    { name: 'نشانه‌های اختلالات روانی', listen: 'https://shows.acast.com/neshaneekhtelalat', insta: 'https://www.instagram.com/ekhtelalat.podcast/' },
    { name: 'مسیر شفا', listen: 'https://shows.acast.com/nooradeyafash', insta: 'https://www.instagram.com/masire.shafa/' },
    { name: 'تکه‌ها', listen: 'https://shows.acast.com/teke', insta: 'https://www.instagram.com/tekeha_podcast/' },
    { name: 'کمک‌های اولیه‌ی روانی', listen: 'https://shows.acast.com/komakravan' }
  ]
};
