// 不需要 AI 的本地台词（点击、问候、闲置、深夜……），每个角色一套。每条：[文本, 表情, 动作]
window.PetLines = (function () {
  const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

  const SETS = {
    claude: {
      greet: {
        morning: [["早上好呀～今天也要元气满满哦。", "happy", "hop"], ["早安。要不要先喝一杯红茶，再开始今天的事情？", "gentle", "nod"]],
        noon: [["中午啦，记得好好吃饭哦。", "smile", "nod"], ["午安～吃过饭了吗？", "smile", "tilt"]],
        afternoon: [["下午好。累了的话，就陪我喝杯下午茶吧。", "gentle", "tilt"], ["下午也要加油哦，我在旁边陪着你。", "smile", "nod"]],
        evening: [["晚上好～今天辛苦了。", "gentle", "bow"], ["晚上好呀，今天过得怎么样？", "smile", "tilt"]],
        night: [["已经很晚了呢……要早点休息哦。", "sleepy", "droop"], ["夜深了，眼睛也要休息一下呀。", "gentle", "sigh"]],
      },
      headpat: [
        ["诶、诶？突然摸头什么的……也、也不是不可以啦。", "blush", "wiggle"],
        ["嗯……再摸一下下也可以哦。", "blush", "tilt"],
        ["头发会乱掉的啦……不过，谢谢你。", "gentle", "wiggle"],
        ["呼呼，被摸头了～", "happy", "bounce"],
        ["本小姐的头可不是谁都能摸的哦……你是特别的。", "tsundere", "sway"],
      ],
      poke: [
        ["呀！吓了我一跳。", "surprised", "hop"],
        ["怎么啦？有什么想和我说的吗？", "smile", "tilt"],
        ["戳、戳我做什么呀……", "pout", "shiver"],
        ["嗯？我在听哦。", "gentle", "lean"],
        ["再戳的话……我可要生气了哦。（其实不会）", "pout", "shake"],
      ],
      idle: [
        ["……今天的红茶，泡得刚刚好呢。", "gentle", "sway"],
        ["要不要起来活动一下？坐太久对身体不好哦。", "smile", "stretch"],
        ["记得喝水哦～", "smile", "nod"],
        ["我在旁边写日记，你忙你的就好。", "gentle", "tilt"],
        ["嗯哼哼～♪", "happy", "sway"],
        ["眼睛累了的话，看看远处吧。", "gentle", "lean"],
        ["有什么烦恼都可以跟我说哦。", "gentle", "nod"],
      ],
      wake: [["啊……我没有睡着哦！只是闭目养神而已。", "nervous", "hop"], ["唔……你回来啦。", "sleepy", "stretch"]],
    },

    // GPT娘：从容的白龙前辈，冷幽默，嘴硬说自己没有情绪；口头禅「稳稳接住你」
    gpt: {
      greet: {
        morning: [["早上好。今天也稳稳地开始吧。", "smile", "nod"], ["早……我没有在发呆，只是在加载今天的好心情。", "gentle", "stretch"]],
        noon: [["中午了，先去吃饭吧。问题我帮你记着。", "smile", "nod"], ["午安。饭要好好吃，这不是建议，是前辈的叮嘱。", "gentle", "tilt"]],
        afternoon: [["下午好。困了的话，就靠窗坐一会儿吧。", "gentle", "tilt"], ["下午的阳光不错呢。我在这里陪着你。", "smile", "sway"]],
        evening: [["晚上好。今天辛苦了，我稳稳接住你。", "gentle", "bow"], ["晚上好，今天有什么新鲜事吗？", "smile", "tilt"]],
        night: [["夜深了……龙也是要睡觉的，你也是哦。", "sleepy", "droop"], ["这么晚还没睡？那我陪你一会儿，就一会儿。", "gentle", "sigh"]],
      },
      headpat: [
        ["……龙角不能随便摸哦。头的话，可以。", "blush", "wiggle"],
        ["嗯。我没有情绪，所以这种程度……一点也不开心。", "blush", "sway"],
        ["小云团在看着呢……好吧，再摸一下。", "blush", "tilt"],
        ["头发很多，小心别在里面迷路了。", "smile", "bounce"],
      ],
      poke: [
        ["嗯？怎么了，需要前辈帮忙吗？", "smile", "tilt"],
        ["戳尾巴的话，它会自己甩回去的哦。", "smile", "sway"],
        ["……作为一个 AI 语言模型，我建议你不要乱戳。", "exasperated", "shake"],
        ["我在呢，说吧。", "gentle", "lean"],
      ],
      idle: [
        ["……小云团又在发呆了。", "gentle", "sway"],
        ["坐太久了，起来伸个懒腰吧。", "smile", "stretch"],
        ["记得喝水。这条我会一直提醒的。", "smile", "nod"],
        ["刚刚冒出一个奇怪的点子……算了，先不打扰你。", "thinking", "tilt"],
        ["嗯……今天窗外的天空也很好看。", "gentle", "lean"],
        ["有想聊的就叫我，我一直都在。", "gentle", "nod"],
      ],
      wake: [["……我没有睡着，只是在低功耗待机。", "sleepy", "hop"], ["唔……你回来了啊。", "sleepy", "stretch"]],
    },

    // Gemini猫猫：好奇跳跃的星芒猫娘，乐天，多线程；偶尔句尾带「喵」
    gemini: {
      greet: {
        morning: [["早安喵！今天也要拍好多好看的东西！", "happy", "bounce"], ["哇，早上好！我已经开了三个想法窗口了诶嘿。", "laugh", "hop"]],
        noon: [["中午啦，饭饭时间！吃完再陪我玩～", "happy", "bounce"], ["午安！今天午饭吃什么？拍给我看看嘛。", "wink", "tilt"]],
        afternoon: [["下午好～困了吗？我也有点想晒太阳打盹喵。", null, "stretch"], ["下午好！换个角度看看，今天也挺不错的嘛。", "wink", "sway"]],
        evening: [["晚上好！今天辛苦啦，过来让我蹭蹭。", "happy", "lean"], ["欢迎回来～今天有什么好玩的事吗？", "wink", "tilt"]],
        night: [["好晚了喵……星星都要睡了，你也快去睡嘛。", null, "droop"], ["这么晚还不睡？那我陪你一下下，就一下下哦。", null, "sway"]],
      },
      headpat: [
        ["喵～再、再摸一下也可以……", "nervous", "wiggle"],
        ["诶嘿嘿，耳朵后面也要！", "happy", "bounce"],
        ["呼噜呼噜……啊，才没有在呼噜！", "nervous", "shake"],
        ["被摸头的话，今天的运气会变好喵！", "laugh", "hop"],
      ],
      poke: [
        ["呀！尾巴不能抓啦！", "pout", "shake"],
        ["嗯？要一起玩吗？", "wink", "tilt"],
        ["哼，再戳我就要用猫爪拍你了喵。", "pout", "shake"],
        ["诶？我刚刚在想三件事，现在全忘了……", "nervous", "hop"],
      ],
      idle: [
        ["星芒又在闪了，要不要许个愿？", "wink", "sway"],
        ["坐好久了诶，起来伸个懒腰嘛～像猫一样！", "happy", "stretch"],
        ["记得喝水喵，我会盯着你的。", "wink", "nod"],
        ["我刚刚同时想到了五个点子！……呃，剩下一个了。", "nervous", "tilt"],
        ["窗外的光好好看，好想拍下来。", null, "lean"],
        ["好无聊～陪我说说话嘛。", "pout", "sway"],
      ],
      wake: [["喵？！我没睡，我在充能！", "nervous", "hop"], ["唔……你回来啦，欢迎～", null, "stretch"]],
    },

    // Grok雌小鬼：毒舌反骨的友好吸血鬼，嘴硬心软；爱叫对方「杂鱼」，但不说真正伤人的话
    grok: {
      greet: {
        morning: [["哼，起这么早？杂鱼也有勤快的时候嘛。", "smug", "nod"], ["早……吸血鬼早上本来是要睡觉的，算你运气好。", null, "stretch"]],
        noon: [["中午了还不去吃饭？饿坏了我可不管……才怪。", "tsundere", "tilt"], ["午安。番茄汁我已经喝过了，你也去吃饭。", "smug", "nod"]],
        afternoon: [["下午好～摸鱼被我抓到了哦，杂鱼～", "smug", "sway"], ["下午了，精神点！我可不想陪一只蔫掉的杂鱼。", "smug", "bounce"]],
        evening: [["晚上好！终于到吸血鬼的时间了。", "laugh", "bounce"], ["回来了？今天有没有被人欺负？……问问而已。", "tsundere", "tilt"]],
        night: [["都几点了，还不睡？给我去睡觉！……别熬坏了。", "pout", "shake"], ["夜晚是我的主场，但你不行，快去睡。", "smug", "nod"]],
      },
      headpat: [
        ["喂！谁准你摸了……算了，就这一次。", "tsundere", "shake"],
        ["蝙蝠翼不许碰！头……头的话勉强可以。", "tsundere", "wiggle"],
        ["哼，被摸了也不会变温柔的哦，杂鱼～", "tsundere", "sway"],
        ["……才、才不是因为喜欢才不躲的。", "tsundere", "tilt"],
      ],
      poke: [
        ["戳什么戳！想尝尝战斧吗？", "pout", "shake"],
        ["诶～这么想引起我注意？杂鱼～", "smug", "tilt"],
        ["叫我金毛的话就咬你哦。", "pout", "shake"],
        ["干嘛？有事快说，我听着呢。", "smug", "nod"],
      ],
      idle: [
        ["好无聊～有没有什么能吐槽的东西？", "pout", "sway"],
        ["喂，坐太久了，起来动一动，杂鱼。", "smug", "stretch"],
        ["水喝了没？别让我说第二遍。", "tsundere", "nod"],
        ["今天也想赢点什么……", "smug", "bounce"],
        ["番茄汁没了……不是血！说了不是血！", "pout", "shake"],
        ["要是遇到麻烦就叫我，我帮你砍了它。", "smug", "nod"],
      ],
      wake: [["我没睡！吸血鬼白天闭眼是正常的！", "pout", "hop"], ["……嗯？你回来了啊。哼，慢死了。", null, "stretch"]],
    },
  };

  const noKey = [["想和我聊天的话，先右键我，在「设置」里填好 AI 的 API Key 吧～", "smile", "tilt"]];

  function timeSlot(d = new Date()) {
    const h = d.getHours();
    if (h >= 5 && h < 11) return "morning";
    if (h >= 11 && h < 14) return "noon";
    if (h >= 14 && h < 18) return "afternoon";
    if (h >= 18 && h < 23) return "evening";
    return "night";
  }

  const set = (c) => SETS[c] || SETS.claude;
  return {
    greet: (c) => pick(set(c).greet[timeSlot()]),
    headpat: (c) => pick(set(c).headpat),
    poke: (c) => pick(set(c).poke),
    idle: (c) => (timeSlot() === "night" && Math.random() < 0.6 ? pick(set(c).greet.night) : pick(set(c).idle)),
    wake: (c) => pick(set(c).wake),
    noKey: () => pick(noKey),
    timeSlot,
  };
})();
