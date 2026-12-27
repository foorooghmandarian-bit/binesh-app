// How well each exercise works, in numbers taken from published studies.
//
// Rules for this file
//   1. A number is copied from the paper named next to it. Nobody estimates one, and the language model never writes one.
//   2. An exercise without a usable study goes into NONE. It gets no number and the page says so.
//   3. `fit` tells the reader how close the study is to the exercise:
//        self  this very exercise was tested
//        near  exercises of the same kind were tested, not exactly this one
//        part  the exercise is one piece of the programme or therapy that was tested
//        piece only one piece of the exercise was tested
//   4. `by` tells who led it in the studies: self (alone), guided (short check-ins), ther (therapist or trainer), '' (mixed or not stated).
//
// Three kinds of numbers
//   d / r   a standardised difference between the groups (or a correlation, turned into one). The build turns it into Cohen's U3 = Φ(d):
//           how many of 100 people who did it ended up better than the average person of the comparison group. No effect = 50,
//           so the page always shows «بدونش ۵۰» beside it. (Smith & Glass 1977 introduced this reading for therapy.)
//   rate    the share the paper itself reports, with the comparison group's share when there is one.
//   more    a relative change the paper reports («۱۰ تا ۱۴٪ بیشتر»).
// `lab` and `fits` replace the usual label and fit sentence where those would not describe the study well; `tag` says in two words what a rate counts.
//
// `proof` holds the figures as they stand in the paper's abstract; tools/verify-evidence.mjs looks them up again.
// `full` marks figures that stand in the full text or in a table and not in the abstract; those were read there.

const T = 'ther', G = 'guided', S = 'self';
const COUPLE = ['زوجی', 'زوج'], CHILD = ['بچه‌ای', 'بچه'];
const WAIT = 'کسایی که منتظرِ درمان بودن', USUAL = 'کسایی که درمانِ معمول گرفتن', NOTHING = 'کسایی که درمانی نگرفتن';

export const EVIDENCE = {
  // ---------- goals and habits ----------
  harkin: { who: 'Harkin et al.', year: 2016, doi: '10.1037/bul0000025', title: 'Does monitoring goal progress promote goal attainment? A meta-analysis of the experimental evidence',
    d: 0.40, k: 138, n: 19951, by: '', did: 'پیشرفتشون رو مرتب ثبت کردن', of: 'توی رسیدن به هدفشون', proof: ['138 studies', '19,951', '0.40'] },
  wang: { who: 'Wang, Wang & Gai', year: 2021, doi: '10.3389/fpsyg.2021.565202', title: 'A Meta-Analysis of the Effects of Mental Contrasting With Implementation Intentions on Goal Attainment',
    d: 0.336, k: 21, n: 15907, by: '', did: 'همین چهار قدم (آرزو، نتیجه، مانع، نقشه) رو رفتن', of: 'توی رسیدن به هدفشون', proof: ['21 empirical studies', '15,907', '0.336'] },
  sheeran: { who: 'Sheeran, Listrom & Gollwitzer', year: 2024, doi: '10.1080/10463283.2024.2334563', title: 'The when and how of planning: Meta-analysis of the scope and components of implementation intentions in 642 tests',
    d: [0.27, 0.66], k: 642, ku: 'آزمون', by: '', did: 'نقشه‌ی «اگه… اون‌وقت…» ساختن', of: 'توی رسیدن به چیزی که می‌خواستن', note: 'بازه داره چون بسته به اینکه هدف یه فکر بوده، یه احساس یا یه رفتار، فرق کرده.', proof: ['642 independent tests', '.27', '.66'] },
  ma: { who: 'Ma et al.', year: 2023, doi: '10.1186/s12966-023-01493-3', title: 'Effects of habit formation interventions on physical activity habit strength: meta-analysis and meta-regression',
    d: 0.31, k: 10, by: '', did: 'با برنامه‌ی عادت‌سازی پیش رفتن', of: 'توی جا افتادنِ عادتِ ورزش', proof: ['Ten eligible studies', '0.31'] },
  kirgios: { who: 'Kirgios et al.', year: 2020, doi: '10.1016/j.obhdp.2020.09.003', title: 'Teaching temptation bundling to boost exercise: A field experiment',
    more: [10, 14], label: 'بیشتر', n: 6792, by: S, say: 'کسایی که یاد گرفتن کتابِ صوتی رو با باشگاه جفت کنن، احتمالِ ورزش کردنشون توی اون هفته، ۱۰ تا ۱۴ درصد بیشتر از بقیه بود.', proof: ['6792', '10–14%'] },
  dai: { who: 'Dai, Milkman & Riis', year: 2014, doi: '10.1287/mnsc.2014.1901', title: 'The Fresh Start Effect: Temporal Landmarks Motivate Aspirational Behavior',
    more: [33, 33], label: 'بیشتر', n: 11912, by: '', say: 'احتمالِ باشگاه رفتن، اولِ هفته ۳۳ درصد، و اولِ ترم ۴۷ درصد بیشتر از بقیه‌ی روزها بود.', note: 'این هل کوتاهه و کم‌کم از بین میره؛ برای همین همون روزِ اول یه قدمِ کوچیک بردار.', lab: 'اولِ هفته', fits: 'این رو تو رفتارِ واقعیِ آدم‌ها دیدن، نه تو یه آزمایش.', full: true, proof: ['33.4%', '47.1%'] },
  burnell: { who: 'Burnell et al.', year: 2025, doi: '10.1016/j.ssmmh.2025.100459', title: 'The effects of social media restriction: Meta-analytic evidence from randomized controlled trials',
    d: 0.17, k: 32, n: 5544, by: S, did: 'یه مدت شبکه‌های اجتماعی رو محدود کردن', of: 'توی حالِ کلی‌شون', proof: ['Thirty-two articles', '5544', '0.17'] },
  magill: { who: 'Magill & Ray', year: 2009, doi: '10.15288/jsad.2009.70.516', title: 'Cognitive-behavioral treatment with adult alcohol and illicit drug users: a meta-analysis of randomized controlled trials',
    d: 0.154, k: 53, by: T, did: 'درمانِ شناختی‌رفتاری با نقشه برای موقعیت‌های پرخطر گرفتن', of: 'توی کم کردنِ مصرف', note: 'این عدد مالِ الکل و مواده و تا یک سال بعد کمتر هم شد.', proof: ['53 controlled trials', '0.154'] },

  // ---------- emotions and stress ----------
  webb_view: { who: 'Webb, Miles & Sheeran', year: 2012, doi: '10.1037/a0027600', title: 'Dealing with feeling: A meta-analysis of the effectiveness of strategies derived from the process model of emotion regulation',
    d: 0.36, k: 306, ku: 'مقایسه', by: S, did: 'سعی کردن همون اتفاق رو یه جورِ دیگه ببینن', of: 'توی آروم‌تر شدن', proof: ['306 experimental comparisons', '0.36'] },
  webb_out: { who: 'Webb, Miles & Sheeran', year: 2012, doi: '10.1037/a0027600', title: 'Dealing with feeling: A meta-analysis of the effectiveness of strategies derived from the process model of emotion regulation',
    d: 0.45, k: 306, ku: 'مقایسه', by: S, did: 'از یه نگاهِ دیگه، مثلِ آدمِ بیرونی، به ماجرا نگاه کردن', of: 'توی آروم‌تر شدن', proof: ['306 experimental comparisons', 'perspective taking', '0.45'] },
  frattaroli: { who: 'Frattaroli', year: 2006, doi: '10.1037/0033-2909.132.6.823', title: 'Experimental disclosure and its moderators: A meta-analysis',
    r: 0.075, k: 146, by: S, did: 'چند روز بی‌پرده درباره‌ی اتفاقِ سختشون نوشتن', of: 'توی حالِ روحی و جسمی‌شون', note: 'میانگینِ اثرش کوچیکه؛ ولی وقتِ کمی می‌خواد و خرجی نداره.', proof: ['One hundred forty-six', '.075'] },
  kjaervik: { who: 'Kjærvik & Bushman', year: 2024, doi: '10.1016/j.cpr.2024.102414', title: 'A meta-analytic review of anger management activities that increase or decrease arousal: What fuels or douses rage?',
    d: 0.63, k: 154, n: 10189, by: '', did: 'بدنشون رو آروم کردن (نفس، شل کردنِ عضله‌ها، مدیتیشن)', of: 'توی کم شدنِ عصبانیت', proof: ['154 studies', '10,189', '0.63'] },
  fincham: { who: 'Fincham et al.', year: 2023, doi: '10.1038/s41598-022-27247-y', title: 'Effect of breathwork on stress and mental health: A meta-analysis of randomised-controlled trials',
    d: 0.35, k: 12, ku: 'کارآزمایی', n: 785, by: '', did: 'تمرینِ نفس انجام دادن', of: 'توی کم شدنِ استرس', proof: ['12 randomised-controlled trials', '785', '0.35'] },
  delaquis: { who: 'Delaquis et al.', year: 2022, doi: '10.1016/j.jad.2021.12.062', title: 'Dialectical behaviour therapy skills training groups for common mental health disorders: A systematic review and meta-analysis',
    d: 0.48, k: 12, ku: 'کارآزمایی', n: 425, by: T, did: 'کلاسِ مهارت‌های DBT رفتن', of: 'توی مدیریتِ هیجانشون', full: true /* the indexes hold no abstract for it */, proof: ['Twelve RCTs', '425', '0.48'] },
  richardson: { who: 'Richardson & Rothstein', year: 2008, doi: '10.1037/1076-8998.13.1.69', title: 'Effects of occupational stress management intervention programs: A meta-analysis',
    d: 0.526, k: 36, n: 2847, by: '', did: 'یه برنامه‌ی مدیریتِ استرس رو گذروندن', of: 'توی کم شدنِ فشار', proof: ['Thirty-six experimental studies', '2,847', '0.526'] },
  lilliengren: { who: 'Lilliengren et al.', year: 2016, doi: '10.1037/pst0000024', title: 'Efficacy of experiential dynamic therapy for psychiatric conditions: A meta-analysis of randomized controlled trials',
    d: [0.39, 0.65], k: 28, n: 1782, by: T, did: 'درمانِ پویشیِ تجربه‌محور گرفتن', of: 'توی بهتر شدنِ حالشون', vs: NOTHING, proof: ['Twenty-eight studies', '1,782', '0.39', '0.65'] },

  // ---------- worry and anxiety ----------
  haug: { who: 'Haug et al.', year: 2012, doi: '10.1016/j.cpr.2012.04.002', title: 'Self-help treatment of anxiety disorders: A meta-analysis and meta-regression of effects and potential moderators',
    d: 0.78, k: 56, ku: 'مقاله', by: S, did: 'با برنامه‌ی خودیاری روی اضطرابشون کار کردن', of: 'توی کم شدنِ اضطراب', vs: 'کسایی که منتظرِ درمان بودن یا دارونما گرفتن', proof: ['56 articles', '0.78'] },
  mayo_self: { who: 'Mayo-Wilson et al.', year: 2014, doi: '10.1016/S2215-0366(14)70329-3', title: 'Psychological and pharmacological interventions for social anxiety disorder in adults: a systematic review and network meta-analysis',
    d: 0.75, k: 101, ku: 'کارآزمایی', n: 13164, by: S, did: 'تنهایی با برنامه‌ی خودیاری روی اضطرابِ اجتماعی‌شون کار کردن', of: 'توی کم شدنِ اضطراب', vs: WAIT, proof: ['101 trials', '13 164', 'self-help without support (-0·75'] },
  mayo_ther: { who: 'Mayo-Wilson et al.', year: 2014, doi: '10.1016/S2215-0366(14)70329-3', title: 'Psychological and pharmacological interventions for social anxiety disorder in adults: a systematic review and network meta-analysis',
    d: 1.19, k: 101, ku: 'کارآزمایی', n: 13164, by: T, did: 'برای اضطرابِ اجتماعی درمانِ شناختی‌رفتاریِ فردی گرفتن', of: 'توی کم شدنِ اضطراب', vs: WAIT, proof: ['101 trials', 'SMD -1·19'] },
  dippel: { who: 'Dippel, Brosschot & Verkuil', year: 2023, doi: '10.1007/s41811-023-00193-x', title: 'Effects of Worry Postponement on Daily Worry: a Meta-Analysis',
    d: 0.313, k: 7, ku: 'کارآزمایی', n: 999, by: S, did: 'نگرانی‌هاشون رو به یه وقتِ ثابت موکول کردن', of: 'توی کوتاه‌تر شدنِ نگرانیِ روزانه', vs: 'کسایی که فقط نگرانی‌هاشون رو ثبت کردن', full: true, proof: ['7 randomized trials', '999', '0.313'] },
  papola: { who: 'Papola et al.', year: 2024, doi: '10.1001/jamapsychiatry.2023.3971', title: 'Psychotherapies for Generalized Anxiety Disorder in Adults: A Systematic Review and Network Meta-Analysis of Randomized Clinical Trials',
    d: 0.74, k: 65, ku: 'کارآزمایی', n: 5048, by: T, did: 'برای نگرانیِ همیشگی درمانِ شناختی‌رفتاری گرفتن', of: 'توی کم شدنِ اضطراب', vs: USUAL, proof: ['65 RCTs', '5048', '-0.74'] },

  // ---------- mood ----------
  cuij_self: { who: 'Cuijpers et al.', year: 2023, doi: '10.1002/wps.21069', title: 'Cognitive behavior therapy vs. control conditions, other psychotherapies, pharmacotherapies and combined treatment for depression: a comprehensive meta-analysis including 409 trials with 52,702 patients',
    d: 0.45, k: 409, ku: 'کارآزمایی', n: 52702, by: S, did: 'تنهایی با برنامه‌ی شناختی‌رفتاری روی افسردگی‌شون کار کردن', of: 'توی کم شدنِ افسردگی', proof: ['409 trials', '52,702', 'unguided self', '0.45'] },
  cuij_ther: { who: 'Cuijpers et al.', year: 2023, doi: '10.1002/wps.21069', title: 'Cognitive behavior therapy vs. control conditions, other psychotherapies, pharmacotherapies and combined treatment for depression: a comprehensive meta-analysis including 409 trials with 52,702 patients',
    d: 0.79, k: 409, ku: 'کارآزمایی', n: 52702, by: T, did: 'برای افسردگی درمانِ شناختی‌رفتاری گرفتن', of: 'توی کم شدنِ افسردگی', proof: ['409 trials', '52,702', '0.79'] },
  alber: { who: 'Alber et al.', year: 2023, doi: '10.2196/41643', title: 'Internet-Based Behavioral Activation for Depression: Systematic Review and Meta-Analysis',
    d: 0.49, k: 12, ku: 'کارآزمایی', n: 3274, by: '', did: 'همین روش رو از راهِ اینترنت انجام دادن', of: 'توی کم شدنِ افسردگی', note: 'شش ماه بعد این فرق دیگه دیده نشد؛ برای همین ادامه دادنش مهمه.', proof: ['12 randomized controlled trials', '3274', '-0.49', '6-month follow-up'] },
  ekers: { who: 'Ekers et al.', year: 2014, doi: '10.1371/journal.pone.0100100', title: 'Behavioural Activation for Depression; An Update of Meta-Analysis of Effectiveness and Sub Group Analysis',
    d: 0.74, k: 25, ku: 'کارآزمایی', n: 1088, by: T, did: 'همین روش رو با درمانگر پیش بردن', of: 'توی کم شدنِ افسردگی', proof: ['-0.74', 'k = 25', 'N = 1088'] },
  stenzel: { who: 'Stenzel et al.', year: 2025, doi: '10.1017/S0033291725000017', title: 'Efficacy of cognitive behavioral therapy in treating repetitive negative thinking, rumination, and worry – a transdiagnostic meta-analysis',
    d: 0.67, k: 55, n: 4970, by: T, did: 'درمانِ شناختی‌رفتاری گرفتن', of: 'توی کم شدنِ فکرهای تکراری', proof: ['55 studies', '4,970', '-0.67'] },
  noetel: { who: 'Noetel et al.', year: 2024, doi: '10.1136/bmj-2023-075847', title: 'Effect of exercise for depression: systematic review and network meta-analysis of randomised controlled trials',
    d: 0.62, k: 51, ku: 'گروهِ آزمایش', n: 1210, by: '', did: 'چند هفته پیاده‌روی کردن یا دویدن', of: 'توی کم شدنِ افسردگی', vs: 'کسایی که درمانِ معمول یا دارونما گرفتن', note: 'کیفیتِ بیشترِ مطالعه‌ها بالا نبود.', proof: ['walking or jogging', 'n=1210', '-0.62'] },
  hickin: { who: 'Hickin et al.', year: 2021, doi: '10.1016/j.cpr.2021.102066', title: 'The effectiveness of psychological interventions for loneliness: A systematic review and meta-analysis',
    d: 0.43, k: 28, n: 3039, by: '', did: 'توی یه برنامه‌ی روان‌شناختی برای تنهایی شرکت کردن', of: 'توی کم شدنِ تنهایی', proof: ['28 studies', '3039', '0.43'] },

  // ---------- how you treat yourself ----------
  wakelin: { who: 'Wakelin, Perman & Simonds', year: 2022, doi: '10.1002/cpp.2586', title: 'Effectiveness of self-compassion-related interventions for reducing self-criticism: A systematic review and meta-analysis',
    d: 0.51, k: 19, ku: 'کارآزمایی', n: 1350, by: '', did: 'تمرین‌های مهربونی با خود رو انجام دادن', of: 'توی کمتر سرزنش کردنِ خودشون', proof: ['Nineteen papers', '1350', '0.51'] },
  galloway: { who: 'Galloway et al.', year: 2022, doi: '10.1080/16506073.2021.1952302', title: 'The efficacy of randomised controlled trials of cognitive behaviour therapy for perfectionism: a systematic review and meta-analysis',
    d: 0.89, k: 15, ku: 'کارآزمایی', n: 912, by: '', did: 'با روشِ شناختی‌رفتاری روی کمال‌گرایی‌شون کار کردن', of: 'توی کم شدنِ ترس از اشتباه', proof: ['15 randomised controlled trials', '912', '0.89'] },
  rozental: { who: 'Rozental et al.', year: 2018, doi: '10.3389/fpsyg.2018.01588', title: 'Targeting Procrastination Using Psychological Treatments: A Systematic Review and Meta-Analysis',
    d: 0.34, k: 12, n: 718, by: '', did: 'با روش‌های روان‌شناختی روی اهمال‌کاری‌شون کار کردن', of: 'توی کمتر عقب انداختنِ کارها', proof: ['12 studies', '718', '0.34'] },
  bhatta: { who: 'Bhattacharya et al.', year: 2023, doi: '10.1016/j.jad.2023.01.047', title: 'Effect of psychotherapy for adult depression on self-esteem: A systematic review and meta-analysis',
    d: 0.63, k: 19, ku: 'کارآزمایی', n: 3423, by: T, did: 'برای افسردگی روان‌درمانی گرفتن', of: 'توی بهتر شدنِ عزتِ نفس', note: 'نتیجه‌ی مطالعه‌ها با هم خیلی فرق داشت.', proof: ['Nineteen studies', '3423', '0.63'] },
  han_val: { who: 'Han & Kim', year: 2022, doi: '10.2196/39182', title: 'The Effects of Internet-Based Acceptance and Commitment Therapy on Process Measures: Systematic Review and Meta-analysis',
    d: 0.28, k: 9, ku: 'کارآزمایی', n: 2079, by: '', did: 'برنامه‌ی اینترنتیِ پذیرش و تعهد (ACT) رو گذروندن', of: 'توی زندگی کردن طبقِ چیزهای مهمشون', full: true, proof: ['9 RCTs', '2079', '0.28'] },
  han_def: { who: 'Han & Kim', year: 2022, doi: '10.2196/39182', title: 'The Effects of Internet-Based Acceptance and Commitment Therapy on Process Measures: Systematic Review and Meta-analysis',
    d: 0.27, k: 6, ku: 'کارآزمایی', n: 1541, by: '', did: 'برنامه‌ی اینترنتیِ پذیرش و تعهد (ACT) رو گذروندن', of: 'توی فاصله گرفتن از فکرهاشون', full: true, proof: ['6 RCTs', '1541', '0.27'] },
  atjak: { who: 'A-Tjak et al.', year: 2015, doi: '10.1159/000365764', title: 'A Meta-Analysis of the Efficacy of Acceptance and Commitment Therapy for Clinically Relevant Mental and Physical Health Problems',
    d: 0.57, k: 39, ku: 'کارآزمایی', n: 1821, by: T, did: 'درمانِ پذیرش و تعهد (ACT) گرفتن', of: 'توی بهتر شدنِ مشکلِ اصلی‌شون', proof: ['39 randomized controlled trials', '1,821', '0.57'] },
  blanck: { who: 'Blanck et al.', year: 2018, doi: '10.1016/j.brat.2017.12.002', title: 'Effects of mindfulness exercises as stand-alone intervention on symptoms of anxiety and depression: Systematic review and meta-analysis',
    d: 0.39, k: 18, n: 1150, by: S, did: 'فقط تمرینِ توجه رو انجام دادن، بدونِ درمانِ دیگه', of: 'توی کم شدنِ اضطراب', proof: ['18 eligible studies', '1150', '0.39'] },
  zhang: { who: 'Zhang et al.', year: 2025, doi: '10.1037/amp0001591', title: 'The impact of self-affirmation interventions on well-being: A meta-analysis',
    d: 0.29, k: 67, ku: 'مقاله', by: S, did: 'درباره‌ی ارزش‌ها و خوبی‌های مهمشون نوشتن', of: 'توی حالِ کلی‌شون', proof: ['67 published articles', '0.29'] },
  carr: { who: 'Carr et al.', year: 2021, doi: '10.1080/17439760.2020.1818807', title: 'Effectiveness of positive psychology interventions: a systematic review and meta-analysis',
    d: 0.39, k: 347, n: 72000, over: true, by: '', did: 'تمرین‌های روان‌شناسیِ مثبت رو انجام دادن', of: 'توی حالِ کلی‌شون', proof: ['347 studies', '72,000', '0.39'] },

  // ---------- sleep, body, work ----------
  jansson: { who: 'Jansson-Fröjmark et al.', year: 2024, doi: '10.1111/jsr.14002', title: 'Stimulus control for insomnia: A systematic review and meta-analysis',
    d: [0.38, 0.85], k: 11, by: '', did: 'همین قانونِ تخت رو اجرا کردن', of: 'توی زودتر و بیشتر خوابیدن', vs: 'کسایی که کاری نکردن', note: 'بیشترِ مطالعه‌هاش مالِ چند دهه پیشه.', proof: ['11 included studies', '0.38', '0.85'] },
  straten: { who: 'van Straten et al.', year: 2018, doi: '10.1016/j.smrv.2017.02.001', title: 'Cognitive and behavioral therapies in the treatment of insomnia: A meta-analysis',
    d: 0.98, k: 87, ku: 'کارآزمایی', n: 6303, by: T, did: 'درمانِ شناختی‌رفتاریِ بی‌خوابی گرفتن', of: 'توی کم شدنِ بی‌خوابی', vs: NOTHING, proof: ['87 randomized controlled trials', '3724', '2579', '0.98'] },
  scullin: { who: 'Scullin et al.', year: 2018, doi: '10.1037/xge0000374', title: 'The effects of bedtime writing on difficulty falling asleep: A polysomnographic study comparing to-do lists and completed activity lists',
    d: 0.63, one: true, n: 57, by: S, did: 'قبل از خواب پنج دقیقه کارهای فردا رو نوشتن', of: 'توی زود خواب رفتن', vs: 'کسایی که کارهای انجام‌شده رو نوشتن', note: 'اون‌ها به‌طورِ متوسط بعد از ۱۶ دقیقه خوابشون برد، بقیه بعد از ۲۵ دقیقه.', full: true, proof: ['15.82', '25.09', '0.63'] },
  williams: { who: 'Williams et al.', year: 2020, doi: '10.1002/14651858.CD007407.pub4', title: 'Psychological therapies for the management of chronic pain (excluding headache) in adults',
    d: 0.32, k: 28, n: 2524, by: T, did: 'برای دردِ مزمن درمانِ شناختی‌رفتاری گرفتن', of: 'توی راحت‌تر انجام دادنِ کارهای روزمره', vs: USUAL, proof: ['-0.32', '2524 participants', '28 studies'] },
  karabinski: { who: 'Karabinski et al.', year: 2021, doi: '10.1037/ocp0000280', title: 'Interventions for improving psychological detachment from work: A meta-analysis',
    d: 0.36, k: 30, n: 3725, by: '', did: 'برای جدا شدن از کار تمرین انجام دادن', of: 'توی جدا کردنِ ذهنشون از کار', proof: ['30 studies', '3,725', '0.36'] },
  oprea: { who: 'Oprea et al.', year: 2019, doi: '10.1080/1359432X.2019.1646728', title: 'Effectiveness of job crafting interventions: a meta-analysis and utility analysis',
    d: 0.31, k: 14, by: '', did: 'یاد گرفتن خواسته‌ها و منابعِ کارشون رو خودشون جابه‌جا کنن', of: 'توی انرژی و علاقه به کار', proof: ['14 eligible studies', '0.31'] },
  malouff: { who: 'Malouff, Thorsteinsson & Schutte', year: 2007, doi: '10.1016/j.cpr.2005.12.005', title: 'The efficacy of problem solving therapy in reducing mental and physical health problems: A meta-analysis',
    d: 0.54, k: 31, n: 2895, by: T, did: 'حلِ مسئله‌ی قدم‌به‌قدم رو با درمانگر یاد گرفتن', of: 'توی بهتر شدنِ حالشون', vs: USUAL, proof: ['31 studies', '2895', 'treatment as usual (d=0.54'] },

  // ---------- couples ----------
  hawkins: { who: 'Hawkins et al.', year: 2008, doi: '10.1037/a0012584', title: 'Does marriage and relationship education work? A meta-analytic study',
    d: [0.43, 0.45], k: 117, by: G, unit: COUPLE, did: 'کلاسِ مهارت‌های رابطه رفتن', of: 'توی درست حرف زدن با هم', proof: ['117 studies', '.43', '.45'] },
  shadish: { who: 'Shadish & Baldwin', year: 2005, doi: '10.1037/0022-006X.73.1.6', title: 'Effects of Behavioral Marital Therapy: A Meta-Analysis of Randomized Controlled Trials',
    d: 0.585, k: 30, ku: 'کارآزمایی', by: T, unit: COUPLE, did: 'زوج‌درمانیِ رفتاری رفتن', of: 'توی بهتر شدنِ رابطه', vs: 'زوج‌هایی که درمانی نگرفتن', proof: ['30 randomized experiments', '.585'] },
  doss: { who: 'Doss et al.', year: 2016, doi: '10.1037/ccp0000063', title: 'A randomized controlled trial of the web-based OurRelationship program: Effects on relationship and individual functioning',
    d: 0.69, one: true, n: 300, by: G, unit: COUPLE, did: 'برنامه‌ی هشت‌ساعته‌ی اینترنتی با همین روش رو گذروندن', of: 'توی رضایت از رابطه', vs: 'زوج‌هایی که منتظر بودن', proof: ['300 heterosexual couples', '0.69'] },
  davis: { who: 'Davis et al.', year: 2016, doi: '10.1037/cou0000107', title: 'Thankful for the little things: A meta-analysis of gratitude interventions',
    d: 0.17, k: 20, by: S, did: 'تمرینِ قدردانی انجام دادن', of: 'توی حالِ کلی‌شون', vs: 'کسایی که یه تمرینِ دیگه انجام دادن', proof: ['.17', 'k = 20'] },
  spengler: { who: 'Spengler et al.', year: 2024, doi: '10.1037/cfp0000233', title: 'A comprehensive meta-analysis on the efficacy of emotionally focused couple therapy',
    rate: 70, k: 20, n: 332, by: T, unit: COUPLE, did: 'زوج‌درمانیِ هیجان‌مدار رفتن', got: 'آخرِ درمان دیگه تو محدوده‌ی پریشونی نبودن', proof: ['20 studies', '332 couples', '70% of couples'] },
  makinen: { who: 'Makinen & Johnson', year: 2006, doi: '10.1037/0022-006X.74.6.1055', title: 'Resolving attachment injuries in couples using emotionally focused therapy: Steps toward forgiveness and reconciliation',
    rate: 63, one: true, n: 24, by: T, unit: COUPLE, did: 'با زوج‌درمانگر روی همچین زخمی کار کردن', got: 'تونستن ازش رد بشن', tag: 'رد شدن ازش', note: 'مطالعه‌ی کوچیکیه: ۱۵ زوج از ۲۴ زوج، بعد از حدودِ ۱۳ جلسه.', proof: ['Twenty-four couples', '15 of the 24 couples', '13 sessions'] },
  marin: { who: 'Marín, Christensen & Atkins', year: 2014, doi: '10.1037/cfp0000012', title: 'Infidelity and behavioral couple therapy: Relationship outcomes over 5 years following therapy',
    rate: 57, one: true, n: 19, by: T, unit: COUPLE, did: 'بعد از رو شدنِ خیانت زوج‌درمانی رفتن', got: 'پنج سال بعد هنوز با هم بودن', tag: 'با هم موندن', note: 'مطالعه‌ی خیلی کوچیکیه: ۸ زوج از ۱۴ زوج. بینِ ۵ زوجی که خیانت تو درمان پنهون مونده بود، ۴ زوج جدا شدن.', proof: ['19 infidelity couples', '80%', '43%'] },
  fehr: { who: 'Fehr, Gelfand & Nag', year: 2010, doi: '10.1037/a0019993', title: 'The road to forgiveness: A meta-analytic synthesis of its situational and dispositional correlates',
    r: 0.42, k: 175, n: 26006, by: '', did: 'از طرفشون عذرخواهی شنیدن', of: 'توی بخشیدنش', vs: 'کسایی که عذرخواهی نشنیدن', lab: 'با عذرخواهی', fits: 'خودِ عذرخواهی سنجیده شده، نه دقیقاً این شکلِ چهارقدمیش.', note: 'این عدد نشون میده عذرخواهی و بخشش چقدر با هم میان؛ همه‌ی مطالعه‌ها آزمایش نبودن.', proof: ['175 studies', '26,006', 'apology (r = .42'] },
  fruhauf: { who: 'Frühauf et al.', year: 2013, doi: '10.1007/s10508-012-0062-0', title: 'Efficacy of Psychological Interventions for Sexual Dysfunction: A Systematic Review and Meta-Analysis',
    d: 0.58, k: 20, ku: 'کارآزمایی', by: T, did: 'برای مشکلِ جنسی‌شون درمانِ روان‌شناختی گرفتن', of: 'توی کم شدنِ مشکل', vs: WAIT, proof: ['20 randomized controlled studies', '0.58'] },

  // ---------- family ----------
  hede: { who: 'Hede, Malouff & Meynadier', year: 2026, doi: '10.1007/s41042-026-00297-7', title: 'A Meta-Analysis of Randomised Controlled Trials on the Efficacy of Assertiveness Training for Social Anxiety',
    d: 0.62, k: 12, ku: 'کارآزمایی', n: 503, by: T, did: 'تمرینِ جرئت‌مندی (گفتنِ خواسته و «نه») انجام دادن', of: 'توی کم شدنِ اضطرابِ اجتماعی', proof: ['12 randomised controlled trials', '503 participants', '0.62'] },
  england: { who: 'England-Mason et al.', year: 2023, doi: '10.1016/j.cpr.2023.102252', title: 'Emotion socialization parenting interventions targeting emotional competence in young children: A systematic review and meta-analysis of randomized controlled trials',
    d: 0.44, k: 15, ku: 'کارآزمایی', by: T, unit: CHILD, did: 'پدر و مادرشون یاد گرفتن با احساسشون همراهی کنن', of: 'توی شناختن و آروم کردنِ احساسشون', proof: ['15 individual trials', '0.44'] },
  england_par: { who: 'England-Mason et al.', year: 2023, doi: '10.1016/j.cpr.2023.102252', title: 'Emotion socialization parenting interventions targeting emotional competence in young children: A systematic review and meta-analysis of randomized controlled trials',
    d: 0.50, k: 15, ku: 'کارآزمایی', by: T, unit: ['پدر و مادری', 'نفر'], did: 'این آموزش‌ها رو دیدن', of: 'توی برخورد با احساسِ بچه‌شون', proof: ['15 individual trials', '0.50'] },
  ollendick: { who: 'Ollendick et al.', year: 2016, doi: '10.1080/15374416.2015.1004681', title: 'Parent Management Training and Collaborative & Proactive Solutions: A Randomized Control Trial for Oppositional Youth',
    rate: 50, base: 0, one: true, n: 134, by: T, unit: CHILD, did: 'خودشون و پدر و مادرشون این روش رو با درمانگر تمرین کردن', got: 'دیگه تشخیصِ نافرمانیِ شدید نداشتن', vs: 'بچه‌هایی که منتظرِ درمان بودن', proof: ['One hundred thirty-four youth', 'Approximately 50%', '0% in the waitlist'] },

  // ---------- loss and decisions ----------
  shear: { who: 'Shear et al.', year: 2016, doi: '10.1001/jamapsychiatry.2016.0892', title: 'Optimizing Treatment of Complicated Grief: A Randomized Clinical Trial',
    rate: 82.5, base: 54.8, one: true, n: 395, by: T, did: 'درمانِ مخصوصِ سوگ رو گذروندن', got: 'خیلی بهتر شدن', vs: 'کسایی که دارونما گرفتن', note: 'این مالِ سوگیه که ماه‌ها تازه مونده؛ سوگِ معمولی بیشترِ وقت‌ها با زمان سبک‌تر میشه.', proof: ['395 bereaved adults', '82.5% vs 54.8%'] },
  stacey: { who: 'Stacey et al.', year: 2024, doi: '10.1002/14651858.CD001431.pub6', title: 'Decision aids for people facing health treatment or screening decisions',
    more: [75, 75], label: 'بیشتر', k: 21, n: 9377, by: S, say: 'کسایی که قبل از تصمیم، سود و هزینه‌ی همه‌ی راه‌ها رو کنارِ هم دیدن، ۷۵ درصد بیشتر از بقیه احتمال داشت چیزی رو انتخاب کنن که با ارزش‌های خودشون جوره.', note: 'این عدد مالِ تصمیم‌های پزشکیه.', lab: 'با راهنمای تصمیم', proof: ['1.75', '21 studies', '9377'] },
  chang: { who: 'Chang et al.', year: 2016, doi: '10.1017/S1930297500004599', title: 'Developing expert political judgment: The impact of training and practice on judgmental accuracy in geopolitical forecasting tournaments',
    more: [6, 11], label: 'دقیق‌تر', by: '', say: 'کسایی که یه آموزشِ کمتر از یک‌ساعته دیدن (که یه تیکه‌ش نگاه کردن به موردهای مشابه بود)، پیش‌بینی‌هاشون ۶ تا ۱۱ درصد دقیق‌تر شد.', note: 'این عدد مالِ پیش‌بینیِ اتفاق‌های دنیاست، نه تصمیم‌های شخصی.', lab: 'با آموزشِ کوتاه', proof: ['less than one hour', '6 to 11%'] },

  // ---------- therapy as a path (for the possibilities) ----------
  lebow: { who: 'Lebow et al.', year: 2012, doi: '10.1111/j.1752-0606.2011.00249.x', title: 'Research on the Treatment of Couple Distress',
    rate: 70, by: T, unit: COUPLE, did: 'زوج‌درمانی رفتن', got: 'ازش نتیجه‌ی خوب گرفتن', proof: ['70% of couples receiving treatment'] },
  christensen: { who: 'Christensen et al.', year: 2010, doi: '10.1037/a0018132', title: 'Marital status and satisfaction five years following a randomized clinical trial comparing traditional versus integrative behavioral couple therapy',
    rate: 50, one: true, n: 134, by: T, unit: COUPLE, did: 'با مشکلِ جدی و قدیمی زوج‌درمانیِ «پذیرش و تغییر» رفتن', got: 'پنج سال بعد هم به‌طورِ محسوسی بهتر از روزِ اول بودن', proof: ['134 chronically and seriously distressed', '50.0% of IBCT couples'] },
  response: { who: 'Cuijpers et al.', year: 2024, doi: '10.1002/wps.21203', title: 'Absolute and relative outcomes of psychotherapies for eight mental disorders: a systematic review and meta-analysis',
    rate: [32, 42], base: [12, 19], k: 441, ku: 'کارآزمایی', n: 33881, by: T, did: 'برای افسردگی یا اضطراب روان‌درمانی گرفتن', got: 'دست‌کم نصفِ علائمشون رفت', vs: 'کسایی که این درمان رو نگرفتن', full: true, proof: ['441 trials', '33,881', '0.42', '0.32'] },
  response_ptsd: { who: 'Cuijpers et al.', year: 2024, doi: '10.1002/wps.21203', title: 'Absolute and relative outcomes of psychotherapies for eight mental disorders: a systematic review and meta-analysis',
    rate: 38, base: 10, k: 441, ku: 'کارآزمایی', n: 33881, by: T, did: 'برای زخمِ یه اتفاقِ سخت (PTSD) روان‌درمانی گرفتن', got: 'دست‌کم نصفِ علائمشون رفت', vs: 'کسایی که این درمان رو نگرفتن', full: true, proof: ['441 trials', '33,881', '0.38'] },
  abbass: { who: 'Abbass, Town & Driessen', year: 2012, doi: '10.3109/10673229.2012.677347', title: 'Intensive Short-Term Dynamic Psychotherapy: A Systematic Review and Meta-analysis of Outcome Research',
    d: 1.18, k: 21, by: T, did: 'روان‌درمانیِ پویشیِ فشرده (ISTDP) گرفتن', of: 'توی بهتر شدنِ حالشون', vs: 'کسایی که این درمان رو نگرفتن', proof: ['21 studies', '1.18'] },
};

// Which study stands behind which exercise: [study, fit, study of the same thing with a therapist]
export const LINK = {
  soft_startup: ['hawkins', 'part', 'shadish'], time_out: ['hawkins', 'part', 'shadish'], repair: ['hawkins', 'part', 'shadish'],
  after_fight: ['hawkins', 'part', 'shadish'], speaker_listener: ['hawkins', 'part', 'shadish'], two_circles: ['hawkins', 'part', 'shadish'], dream_behind: ['hawkins', 'part', 'shadish'],
  thanks: ['davis', 'near'], good_news: ['carr', 'part'], say_sorry: ['fehr', 'near'],
  benefit_doubt: ['webb_view', 'near'], check_story: ['webb_view', 'near'],
  cycle_map: ['spengler', 'part'], need_under: ['spengler', 'part'], attach_signal: ['spengler', 'part'],
  deep_map: ['doss', 'part'], heal_injury: ['makinen', 'near'], affair_stages: ['marin', 'part'], rebuild_trust: ['marin', 'part'],
  sensate: ['fruhauf', 'part'], brakes: ['fruhauf', 'part'], responsive: ['fruhauf', 'part'], sex_talk: ['fruhauf', 'part'], mindful_touch: ['fruhauf', 'part'],
  i_position: ['hede', 'near'], boundary: ['hede', 'near'], dear_man: ['hede', 'near'], fog_pause: ['hede', 'near'], pause_yes: ['hede', 'near'],
  emotion_coach: ['england', 'part'], repair_child: ['england_par', 'near'], solve_with_child: ['ollendick', 'self'],
  ladder: ['haug', 'part'], drop_safety: ['haug', 'part'], panic_surf: ['haug', 'part'], most_likely: ['haug', 'part'],
  outward: ['mayo_self', 'part', 'mayo_ther'], worry_time: ['dippel', 'self'], uncertainty: ['papola', 'part'], slow_breath: ['fincham', 'near'],
  thought_record: ['cuij_self', 'part', 'cuij_ther'], experiment: ['cuij_self', 'part', 'cuij_ther'], blame_pie: ['cuij_self', 'part', 'cuij_ther'],
  activation: ['alber', 'self', 'ekers'], rumination_switch: ['stenzel', 'part'], small_wins: ['ma', 'near'], reach_out: ['hickin', 'part'], people_map: ['hickin', 'part'],
  reappraise: ['webb_view', 'self'], third_person: ['webb_out', 'near'], friend_view: ['webb_out', 'near'], expressive: ['frattaroli', 'self'], cool_down: ['kjaervik', 'self'],
  opposite: ['delaquis', 'part'], coping_fit: ['richardson', 'part'], triangle_notice: ['lilliengren', 'part'],
  sc_break: ['wakelin', 'part'], friend_letter: ['wakelin', 'part'], good_enough: ['galloway', 'part'], five_min: ['rozental', 'part'], bottom_line: ['bhatta', 'part'],
  values: ['han_val', 'part', 'atjak'], defusion: ['han_def', 'part', 'atjak'], mindful: ['blanck', 'near'], five_good: ['zhang', 'near'],
  stimulus: ['jansson', 'self', 'straten'], wind_down: ['scullin', 'piece'], move: ['noetel', 'near'], pacing: ['williams', 'part'],
  detach_ritual: ['karabinski', 'near'], demands_resources: ['oprea', 'near'], solve: ['malouff', 'self'], oscillate: ['shear', 'part'],
  balance_sheet: ['stacey', 'near'], outside_view: ['chang', 'part'],
  if_then: ['sheeran', 'self'], woop: ['wang', 'self'], track: ['harkin', 'self'], pair_up: ['kirgios', 'self'], fresh_start: ['dai', 'near'], phone_fence: ['burnell', 'near'], slip_plan: ['magill', 'part'],
};

// Exercises for which no study with a usable number was found. An empty text means the general sentence is enough;
// otherwise the text says what is known, with its source.
export const NONE = {
  five_one: ['تو پژوهش‌های گاتمن، زوج‌های پایدار ۸۶٪ وقت‌ها به این توجه‌خواهی‌ها جواب می‌دادن و زوج‌های به‌هم‌ریخته ۳۳٪؛ ولی این مقایسه‌ی زوج‌هاست، نه نتیجه‌ی تمرین.', { who: 'Gottman & Schwartz Gottman', year: 2024, book: 'Fight Right' }],
  new_together: ['تو یه کارآزمایی با ۱۰۱ زوج، چهار هفته کارِ هیجان‌انگیز با هم رضایت از رابطه رو بالا برد؛ ولی خلاصه‌ی مقاله عددی برای درصد نداده.', { who: 'Coulter & Malouff', year: 2013, doi: '10.1037/a0031719', title: 'Effects of an intervention designed to enhance romantic relationship excitement: A randomized-control trial', proof: ['One hundred one couples', '4-week'] }],
  fair_witness: ['تو یه آزمایشِ دوساله با ۱۲۰ زوج، همین نوشتنِ هفت‌دقیقه‌ای جلوی پایین اومدنِ رضایت رو گرفت؛ ولی مقاله عددی برای درصد نداده.', { who: 'Finkel et al.', year: 2013, doi: '10.1177/0956797612474938', title: 'A Brief Intervention to Promote Conflict Reappraisal Preserves Marital Quality Over Time', proof: ['120 couples', '2-year study'] }],
  forgive_self: ['یه کتابِ کارِ شش‌ساعته تو یه کارآزمایی با ۲۰۴ دانشجو بخشیدنِ خود رو بیشتر و سرزنش رو کمتر کرد؛ ولی خلاصه‌ی مقاله عددی برای درصد نداده.', { who: 'Griffin et al.', year: 2015, doi: '10.1037/cou0000060', title: 'Efficacy of a self-forgiveness workbook: A randomized controlled trial with interpersonal offenders', proof: ['N = 204', '6-hr'] }],
  no_contact: [], who_am_i: [], makes_sense: [], whole_task: [], beside_them: [], stay_go: [], direct_talk: [], guilt_check: [], needs3: [], two_homes: [],
  calm_observer: [], step_back: [], grounding: [], follow_up: [], ask_support: [], name_it: [], deed_not_self: [], regret_use: [],
  premortem: [], small_trial: [], regret_lens: [], good_enough_choice: [],
  quiet_safety: [], // a safety plan is not something to rate; the page shows nothing here
};

// Research cards that stand for a path one can take (used in «احتمالات»): the number belongs to that path.
// Where the same thing was tested both alone and with a therapist: [alone, with a therapist].
export const PATHS = {
  couplerx: 'lebow', ibct: 'christensen', eft: 'spengler', affair: 'marin', injury: 'makinen', griefrx: 'shear', cps: 'ollendick', prep: 'hawkins',
  cbtmeta: 'response', traumarx: 'response_ptsd', istdp: 'abbass', cbti: 'straten', guided: ['cuij_self', 'cuij_ther'], cog: ['cuij_self', 'cuij_ther'], pst: 'malouff', problem: 'malouff', ba: ['alber', 'ekers'], act: ['han_val', 'atjak'], social: ['mayo_self', 'mayo_ther'],
  exercise: 'noetel', mind: 'blanck', assert: 'hede', worry: 'dippel', lonelymeta: 'hickin', angermeta: 'kjaervik', write: 'frattaroli', screen: 'burnell', bootzin: ['jansson', 'straten'],
  ifthen: 'sheeran', woop: 'wang', monitor: 'harkin',
};
