// 一个字读出来是哪种嘴型：0 啊  1 衣  2 呜  3 诶  4 哦；标点停顿返回 -1；其他符号返回 null。
// 不带拼音库：系统自带「按拼音排序」，把每段读音开头的一个字当路标，看这个字落在哪两个路标之间就知道读音。
// 生僻多音字可能不准，只影响嘴型，不影响文字。
window.PetVowels = (function () {
  const MARKS = "阿0杯3逼1边0憋3宾1拨4逋2擦0册3叉0车3吃1冲4出2揣0吹3春2戳4疵1匆4粗2汆0崔3村2搓4耷0得3低1嗲0爹3丁1丢4督2端0堆3吨2多4婀3发0飞3否4夫2"
    + "旮0戈3工4估2瓜0归3衮2郭4哈0诃3轰4乎2花0灰3昏2豁4讥1加0阶3巾1扃4居2捐0噘3军2咔0苛3空4刳2夸0亏3坤2扩4垃0仂3哩1俩0咧3拎1溜4噜2孪0掠3抡2啰4"
    + "妈0么3咪1眠0乜3民1谬4母2拿0讷3妮1拈0捏3您1妞4奴2暖0疟3挪4趴0呸3丕1偏0撇3拼1坡4仆2七1掐0切3钦1邛4区2圈0缺3裙2然0惹3日1戎4如2软0蕤3闰2若4"
    + "仨0色3杀0奢3尸1收4书2刷0水3吮2说4司1松4苏2酸0虽3孙2唆4他0忑3剔1天0贴3厅1通4凸2湍0推3吞2托4哇0危3倭4乌2夕1虾0些3心1凶4戌2轩0靴3勋2"
    + "丫0椰3一1哟4迂2鸢0曰3晕2匝0则3扎0蜇3之1中4朱2抓0追3谆2拙4孜1宗4租2钻0嘴3尊2昨4";
  const marks = [...MARKS].reduce((r, c, i, all) => (i % 2 ? r : [...r, [c, +all[i + 1]]]), []);
  let cmp = null;
  try {
    const c = new Intl.Collator("zh-Hans-CN-u-co-pinyin");
    if (c.compare("阿", "昨") < 0 && c.compare("中", "一") > 0) cmp = c.compare;
  } catch { /* 系统没有拼音排序：下面用编码随便选一种，嘴仍然会动 */ }

  const LATIN = { a: 0, i: 1, y: 1, u: 2, w: 2, e: 3, o: 4 };
  const KANA = [0, 1, 2, 3, 4];
  const cache = new Map();

  function han(ch) {
    if (!cmp) return ch.charCodeAt(0) % 5;
    let a = 0, b = marks.length - 1;
    while (a < b) { const m = (a + b + 1) >> 1; if (cmp(marks[m][0], ch) <= 0) a = m; else b = m - 1; }
    return marks[a][1];
  }
  /** 假名：按五十音排，每行都是 a i u e o */
  function kana(ch) {
    const base = ch.normalize("NFD")[0].charCodeAt(0), c = base >= 0x30a1 ? base - 0x60 : base;
    const rows = "ぁぃぅぇぉあいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもらりるれろ", at = rows.indexOf(String.fromCharCode(c));
    if (at >= 0) return KANA[at % 5];
    return { や: 0, ゆ: 2, よ: 4, ゃ: 0, ゅ: 2, ょ: 4, わ: 0, を: 4, ん: 2, っ: 2 }[String.fromCharCode(c)] ?? 0;
  }

  function of(ch) {
    if (/[，。！？；：、,.!?;:…～~—\n]/.test(ch)) return -1;
    if (/[a-z]/i.test(ch)) return LATIN[ch.toLowerCase()] ?? null; // 英文只看元音字母
    if (/\d/.test(ch)) return [1, 1, 3, 0, 1, 2, 4, 1, 0, 4][+ch]; // 零一二三四五六七八九
    if (/[\u3041-\u3096\u30a1-\u30fa]/.test(ch)) return kana(ch);
    if (!/[\u3400-\u9fff]/.test(ch)) return null;
    if (!cache.has(ch)) cache.set(ch, han(ch));
    return cache.get(ch);
  }
  return { of, marks, sorted: !!cmp };
})();
