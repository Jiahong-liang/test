#!/usr/bin/env python3
"""大坦承相關九場跟五十部比（第六次）：打分 → 互相反駁＋點名質問 → 回答＋問答題 → 再反駁 → 濾鏡（自己說＋原文實測）→ 最後分數。

用法：python -X utf8 九場.py 輸出夾 輪次（r1 r2 r3 r4 test r5 r6）；已經交卷的不重跑。
評審：agy（Gemini neon、carbon）、Claude（Opus、Sonnet）。agy 走 stream-json 標準輸入，不受命令列長度限制。
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); OUT, RND = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
WHO = {'甲': 'gemini-4-neon-high', '乙': 'claude-opus-5-6', '丙': 'gemini-4-carbon-high', '丁': 'claude-sonnet-5-6'}
T = open(os.path.join(HERE, '..', '經典場閱讀版.md'), encoding='utf8').read()
SKIP = ('剪頭髮', '那天晚上以後')  # 玩家 2026/12/29：這兩場不評
P = [p for p in re.split(r'(?m)^## ', T[T.index('## 燒信'):])[1:] if not p.startswith(SKIP)]
NAMES = [p.split('\n')[0].strip() for p in P]; assert len(P) == 9, NAMES
TEXT = '\n\n'.join('【第%d場】%s' % (i + 1, p.strip().rstrip('-').strip()) for i, p in enumerate(P))
W = '''喬伊斯〈死者〉｜契訶夫〈帶小狗的女士〉｜魯迅〈傷逝〉｜張愛玲〈紅玫瑰與白玫瑰〉｜張愛玲〈傾城之戀〉｜沈從文〈丈夫〉｜黃春明〈兒子的大玩偶〉｜袁瓊瓊〈自己的天空〉｜黃麗群〈海邊的房間〉｜班宇〈逍遙遊〉｜海明威〈白象似的群山〉｜瑞蒙・卡佛〈當我們討論愛情，我們在討論什麼〉｜鍾芭・拉希莉〈停電時分〉（A Temporary Matter）｜Tobias Wolff〈Say Yes〉｜曼斯菲爾德〈陌生人〉（The Stranger）｜艾莉絲・孟若〈熊過山來〉｜安妮・普露〈斷背山〉｜James Salter〈Last Night〉｜克萊兒・吉根〈So Late in the Day〉｜Kristen Roupenian〈Cat Person〉｜村上春樹〈Drive My Car〉｜太宰治〈維榮之妻〉｜川端康成〈伊豆的舞孃〉｜絲山秋子〈沖で待つ〉（在海上等你）｜安妮・艾諾《簡單的熱情》
哈代《黛絲姑娘》：新婚夜，兩人互相坦白那場｜張愛玲《半生緣》：世鈞和曼楨多年後在飯館重逢那場｜錢鍾書《圍城》：結尾鴻漸和柔嘉大吵那場｜托爾斯泰《安娜・卡列尼娜》：賽馬後在馬車上，安娜向丈夫承認那場｜托爾斯泰《安娜・卡列尼娜》：婚前列文把日記拿給吉娣看，吉娣哭那場｜伊迪絲・華頓《純真年代》：餞別晚宴後，梅告訴紐蘭她懷孕那場｜麥克尤恩《在切瑟爾海灘上》：新婚夜失敗後，兩人在海灘上吵架那場｜麥克尤恩《贖罪》：圖書館那場｜理查・葉慈《真愛旅程》：Frank 坦承外遇，April 說不在乎那場｜莎莉・魯尼《正常人》：Marianne 要 Connell 打她，他不肯那場｜莎莉・魯尼《與朋友的對話》：結尾 Frances 和 Nick 講電話那場｜村上春樹《挪威的森林》：直子二十歲生日那晚｜川端康成《雪國》：駒子喝醉後半夜闖進島村房間那場｜川上弘美《老師的提包》：月子和老師在一起以後到老師過世那段｜江國香織《きらきらひかる》（閃亮的星）：笑子和睦月吵架、笑子哭鬧那場｜石黑一雄《長日將盡》：史蒂文斯和肯頓小姐最後在公車站那場｜André Aciman《以你的名字呼喚我》：第一夜到隔天早上｜Audrey Niffenegger《時空旅人之妻》：選夫妻相處最好的一場｜瑪格麗特・米契爾《飄》：結尾 Rhett 要離開那場｜夏綠蒂・勃朗特《簡愛》：婚禮中斷以後，羅徹斯特求她留下那場｜吉莉安・弗琳《控制》：Amy 回來以後，兩人在淋浴間攤牌那場｜平野啟一郎《日間演奏會散場時》：選兩人相處最好的一場｜J.K. Rowling《哈利波特：死神的聖物》：Ron 回來、毀掉小金匣那場｜顧漫《何以笙簫默》：重逢後他要她去登記結婚那場｜Colleen Hoover《It Ends with Us》：生產後 Lily 向 Ryle 提離婚那場'''.replace('\n', '｜').split('｜')
assert len(W) == 50
import random
ORDER = list(range(50)); random.Random(20261229).shuffle(ORDER); W = [W[i] for i in ORDER]
LIST = '\n'.join('%d. %s' % (i + 1, w) for i, w in enumerate(W))
BG = '''下面是一部很長的連載小說裡的九場，一天一天寫，照時間順序排。作者不具名。

【前情】Ellery（Eli）和 Idalie（Ida）是巫師，二十歲，學生時代就在一起。去年（1998）五月打仗那晚，他要離開，她叫他自己回來，他說好，兩人就這樣訂了婚。他沒有回來。大家以為他死了，其實他失去記憶，在法國一個港口的咖啡店洗杯子。兩人之間有一種感應：她很痛的時候，他胸口會悶；她也感覺得到他還活著，只是找不到人。1999 年六月，她走進巴黎一家酒館，他在裡面打工，不認得她。秋天他慢慢想起來，只有打仗那一晚永遠想不起來。兩人大吵一架，後來和好，她說那一年還有事沒講完。十一月底他求了婚，12/4 搬進一間小套房。她在家族的代理行上班，三點下班。

【很重要：中間還有很多場】你看到的是抽出來的九場。1999/12/8 到 2000/6/17 中間，故事裡過了六個月，已經排好六十幾場（她自己去把頭髮剪短、他慢慢不再那麼小心碰她、生日、看房子、超市、跟她爸談判、他一個人回港口、挑婚戒、試蛋糕、他準備考試、唱片被裝錯七次、他每次都默默換回去等等），一天至少三回合，只是還沒有上演、還沒有寫，所以你看不到。讀者會走過那些日子才讀到六月。
- 所以「怎麼忽然就六月了」「這件事前面沒有交代」「才剛講過又講一次」，請先想：真的讀者中間隔了六十幾場，這還是不是問題。
- 但是單場裡面的毛病（誰在講話分不清、講得太白、太巧）照樣要講。

【評分規則】
格局（時代、階級、戰爭有多大）和代價（有沒有人死、分手、毀掉一生）兩邊都不算。兩個人吵完和好，不比生離死別低，也不比它高。只看六格：句子、人物、對白、留白、動作細節、轉折。
分數 0–10，可以到小數一位：5＝類型小說的平均，7＝好文學小說裡的好場面，8＝可以進名家選集，9＝同類場面裡最好的那幾場，9.5 以上幾乎不給。我們的九場和那五十部用同一把尺。作者沒有名字不壓低，也不客氣抬高。有寫哪一場的，只評那一場，不算整本書。露骨的地方不扣分也不加分。
'''
FMT = '分隔一律用全形「｜」，一行一筆，不要表格、不要粗體。繁體中文，台灣口語，說實話，不客套。\n'
WORKS = '【五十部】\n' + LIST + '\n'
Q1 = BG + '\n' + FMT + '''【題目】九場全部看完再打分。
一、主要評兩場：第 2 場〈大坦承〉和第 3 場〈大坦承隔天〉。每場一行：
六格｜場次編號｜句子｜人物｜對白｜留白｜動作｜轉折
兩場當一篇的總分一行：
兩場｜分數｜最好的一件事（引原句）｜最弱的一件事（引原句）
二、九場各別，每場一行：
場｜場次編號｜分數｜最好的一句｜最弱的一句（沒有就寫無）｜為什麼是這個分，30 字內
三、九場當一部連戲：
連戲｜分數｜為什麼，60 字內
四、五十部每部一行。字母講的是那部作品：A 高很多、B 高一些、C 差不多、D 低一些、E 低很多。記不得那部就分數和字母都寫 ?，不要猜：
作｜編號｜分數｜跟「兩場」比的字母｜跟「連戲」比的字母｜那部作品裡的具體細節當理由，30 字內
五十行都要寫完。

''' + WORKS + '\n【九場全文】\n' + TEXT
QA = '''1. 〈大坦承〉浴室裡沒有引號、一路逗號，你在哪一句分不清是誰在講？引出來；沒有就說沒有。
2. 水燙了，他沒有關。你認為他當下在想什麼？讀完六月（第 4、6 場）以後，你的答案有沒有變？
3. 她那天講的事裡面，哪一句最重？是「我跟別人睡過」，還是別句？為什麼？
4. 信裡鎖門那一晚，有沒有把她寫成受害者、或是替她開脫？引句。
5. 〈隔天〉床上寫得這麼細，換成一句「他們做愛了」會少掉什麼？只寫「少了親密感」不算回答。
6. 〈隔天〉到底誰在照顧誰？
7. 只能印一場，印〈大坦承〉還是〈隔天〉？兩場一起印有沒有比較好？
8. 兩場裡你最想刪的一句。刪了會弄壞什麼？
9. 〈燒信〉這麼短，擺在〈大坦承〉前一天，有沒有必要？燒掉的是哪一疊，你看得出來嗎？
10. 〈大坦承〉是他講的、〈隔天〉是她的角度。換了人看，前一天的哪一句意思變了？
11. 從第 1 場到第 9 場，兩個人有沒有真的變？各引一句以前講不出來、後來講得出來的話；沒有就說沒有。
12. 〈念信那晚〉「我要你痛」講完接笠螺那隻手，是更重還是洩掉？
13. 她換了七次唱片、他每天偷偷考自己，兩個人都不講。你信嗎？哪裡讓你信或不信？
14. 〈拉開書架〉跟〈大坦承〉同一間浴室、換她幫他洗。半年後的讀者會覺得是還債、還是重演？哪一句是真的新的？
15. 〈有。〉她晚了好幾個小時才答。這一個字值不值得一整場？
16. 〈我討厭你問。〉是喜劇的床戲。好笑有沒有妨礙它動人？跟〈隔天〉比，兩個人變了什麼？
17. 〈襪子〉〈二比一〉都很短。算完整的一場，還是過場？停在〈二比一〉好不好？
18. 知道中間還有六十幾場，哪些你本來覺得是毛病的，其實不是？哪些還是毛病？
19. 到最後兩個人誰欠誰？你會原諒他燙她、原諒她故意讓自己受傷嗎？
20. 把魔法和「痛會傳過去」整個拿掉，這九場剩幾成？哪幾場完全不受影響？
21. 哪一種寫法出現到你看得見作者？指出是第幾場、第幾次。
22. 九場從最好排到最弱。哪一場換別的作者也寫得出來？
23. Ellery 和 Idalie，哪一個比較像活人？另一個差在哪一句？
24. 五十部裡，選一部代表「兩場」的水準，選一部代表「連戲」的水準。不准選分數差 0.5 以上的。
25. 你給我們的分數裡，有多少是因為「克制、留白」剛好是你的口味？一個喜歡直接、熱烈的好讀者會給幾分？
26. 你最怕自己哪裡看走眼？
'''
def rd(r, k): 
    with open(os.path.join(OUT, '%s_%s.txt' % (r, k)), encoding='utf8') as f: return f.read()
def others(r, k): return '\n\n'.join('＝＝評審%s＝＝\n%s' % (o, rd(r, o)) for o in WHO if o != k)
def parse(k, *rs):
    d = {'場': {}, '作': {}, '兩場': None, '連戲': None}
    num = lambda x: float(x) if re.fullmatch(r'\d+(\.\d+)?', x.strip()) else None
    for r in rs:
        for l in rd(r, k).split('\n'):
            c = [x.strip() for x in l.strip().strip('-* ').split('｜')]
            if c[0] in ('場', '作') and len(c) >= 3 and re.fullmatch(r'\d+', c[1]): d[c[0]][int(c[1])] = (num(c[2]), c[3:5]) 
            elif c[0] in ('兩場', '連戲') and len(c) >= 2 and num(c[1]) is not None: d[c[0]] = num(c[1])
    return d
def gaps(rs, n=16):
    D = {k: parse(k, *rs) for k in WHO}; out = []
    for i in range(1, 51):
        v = [D[k]['作'].get(i, (None,))[0] for k in WHO]; g = [x for x in v if x is not None]
        if len(g) > 1: out.append((max(g) - min(g), i))
    return [i for _, i in sorted(out, reverse=True)[:n]]
def prompt(k):
    me = '你是評審%s。另外幾位是%s。\n' % (k, '、'.join('評審' + o for o in WHO if o != k))
    deb = '規矩：反駁要講具體的東西，引原句或那部作品裡的細節。誰拿格局、代價、名氣當理由，直接抓出來。不要因為人數少就改，也不要為了表示有在辯論就改；被說服才改，並寫是被哪一點說服。\n'
    base = BG + '\n' + me + FMT
    full = '\n【九場全文】\n' + TEXT
    if RND == 'r1': return Q1
    if RND == 'r2':
        return base + deb + '''【題目】下面是你第一次的分數，和另外三位的。
一、五十部裡你們差最多的這幾部：%s。每部一行：
反｜編號｜反駁哪一位｜他哪裡講錯或講得不夠（具體）｜你現在的分數｜維持，或是被哪一點說服
二、九場裡，你跟別人差 0.4 以上的每一場，加上「兩場」「連戲」，每個一行：
反場｜場次編號或兩場或連戲｜反駁哪一位｜理由，引原句｜你現在的分數｜維持，或是被哪一點說服
三、點名質問：向另外三位每人提兩個最難回答的問題，要抓他這次說過的話，不准問空泛的。每題一行：
問｜問評審誰｜問題
''' % '、'.join(map(str, gaps(['r1']))) + '\n' + WORKS + '\n【你自己】\n' + rd('r1', k) + '\n\n' + others('r1', k) + full
    if RND == 'r3':
        qs = [l.split('｜') for o in WHO if o != k for l in [m.strip() for m in rd('r2', o).split('\n')] if l.startswith('問｜') for l in [l + '｜' + o]]
        mine = '\n'.join('問%d（評審%s問你）：%s' % (i + 1, c[-1], '｜'.join(c[2:-1])) for i, c in enumerate([c for c in qs if k in c[1]]))
        return base + '【題目】先回答別的評審點名問你的，再回答二十六題。每題 80 字內，要引原句的就引。\n一、每題一行：答｜問幾｜你的回答｜認錯，或不認\n' + mine + '\n\n二、每題一行：題｜題號｜你的回答\n' + QA + '\n' + WORKS + '\n【你第一次的分數】\n' + rd('r1', k) + '\n\n【你第二輪】\n' + rd('r2', k) + full
    if RND == 'r4':
        return base + deb + '''【題目】另外三位答完了。
一、二十六題裡，挑你最不同意的八個回答，每個一行：
駁｜題號｜評審誰｜他說什麼｜為什麼不對，引原句
二、每個人點名被問的，誰在閃？一位一行：
閃｜評審誰｜哪一題｜他閃掉了什麼（沒有閃就寫沒有）
三、你自己有哪幾題被說服、要改答案：
改答｜題號｜新的回答｜被誰說服
四、再向另外三位各問一個追問，專問他對「作品名氣」和「我們這篇」有沒有雙重標準：
追問｜評審誰｜問題
''' + '\n【題目原文】\n' + QA + '\n' + WORKS + '\n【你自己】\n' + rd('r3', k) + '\n\n' + others('r3', k) + full
    if RND == 'r5':
        ask = '\n'.join('追問（評審%s問你）：%s' % (o, l.split('｜', 2)[2]) for o in WHO if o != k for l in [m.strip() for m in rd('r4', o).split('\n')] if l.startswith('追問｜') and k in l.split('｜')[1])
        return base + '''【題目】這一輪只談濾鏡：分數裡有多少不是來自那幾頁文字。老實估，寫 0 也可以，但是要講得出為什麼是 0。
一、回答追問，一題一行：答｜評審誰｜回答
二、你對名作的濾鏡，每種一行：濾鏡｜哪一種｜平均多給幾分｜證據。種類至少有：名氣和文學史地位、讀過別人的評論、記得的是最好的幾句而忘了平淡的地方、整本書的份量漏進單場。
三、你對我們這九場的偏差，每種一行，正數＝多給、負數＝少給：我們｜哪一種｜幾分｜證據。種類至少有：全文就在眼前、作者不具名、看起來像 AI 寫的就懷疑、合你的口味、知道這是同一部所以前後會互相加分。
四、五十部扣掉濾鏡以後，每部一行（? 的跳過）：扣｜編號｜原本分數｜扣掉幾分｜扣完幾分。每部要分開想，不准全部扣一樣。
五、我們扣掉偏差以後：扣我們｜1 到 9 或兩場或連戲｜原本分數｜加減幾分｜最後幾分。十一行。
''' + '\n' + WORKS + '\n【你的分數（第一輪）】\n' + rd('r1', k) + '\n\n【你第二輪改過的】\n' + rd('r2', k) + '\n\n' + ask + full
    if RND == 'r6':
        return base + deb + '''【題目】最後一輪。下面有四位各自估的濾鏡，還有一個實測。
''' + open(os.path.join(OUT, 'measure.txt'), encoding='utf8').read() + '''
一、挑別人扣太少或扣太多的，最多八條：駁扣｜編號或場次｜評審誰｜為什麼
二、最後分數，扣掉濾鏡以後的。五十部每部一行（? 的跳過）：作｜編號｜最後分數｜跟「兩場」比的字母｜跟「連戲」比的字母（A 那部高很多、B 高一些、C 差不多、D 低一些、E 低很多）
三、場｜1 到 9｜最後分數，九行；兩場｜最後分數；連戲｜最後分數
四、判｜兩場大概跟哪三部同級｜連戲大概跟哪三部同級｜你還留著的最大懷疑
五、改｜最值得改的一處，引原句，怎麼改；沒有就寫無
''' + '\n' + WORKS + '\n【你自己】\n' + rd('r5', k) + '\n\n' + others('r5', k) + full
def test_prompt(k):
    f = lambda n: open(os.path.join(HERE, '對手', n + '.txt'), encoding='utf8').read().strip()
    items = [('陌生人', f('陌生人')), ('大坦承', P[1].split('\n', 1)[1].strip().rstrip('-').strip()), ('傷逝', f('傷逝')), ('白象', f('白象')), ('黛絲', f('黛絲')), ('隔天', P[2].split('\n', 1)[1].strip().rstrip('-').strip()), ('死者', f('死者'))]
    if k in '丙丁': items = items[::-1]
    return FMT + '''下面有七段小說，順序是亂排的，有的是節錄。只看眼前這些字打分，不管是誰寫的、哪一種語言、出不出名。認得出來也照眼前的字評。
格局和代價不算，只看句子、人物、對白、留白、動作細節、轉折。0–10 可以到小數一位：5＝類型小說的平均，7＝好文學小說裡的好場面，8＝可以進名家選集，9＝同類場面裡最好的那幾場。
每段一行：段｜第幾段｜分數｜最弱的一句（引原句）｜認得是哪一篇嗎（不認得就寫不認得）

''' + '\n\n'.join('【第%d段】\n%s' % (i + 1, t) for i, (n, t) in enumerate(items)) , [n for n, _ in items]
def ask(k):
    f = os.path.join(OUT, '%s_%s.txt' % (RND, k))
    if os.path.exists(f): return k, '已有'
    p = test_prompt(k)[0] if RND == 'test' else prompt(k)
    m = WHO[k]; env = {a: b for a, b in os.environ.items() if not a.startswith('CLAUDE')}; d = tempfile.mkdtemp()
    if m.startswith('gemini'):
        cmd = ['agy', '-p', '', '--input-format', 'stream-json', '--output-format', 'stream-json', '--model', m, '--disable-slash-commands', '--print-timeout', '1100s']
        inp = json.dumps({'event': 'user', 'message': {'content': p + '\n\n只用文字回答，不要用任何工具、不要讀檔、不要寫檔。'}}, ensure_ascii=False) + '\n'
    else:
        cmd = ['claude', '-p', '--model', m, '--system-prompt', '你是嚴格、誠實的小說評審，用繁體中文回答。', '--tools', '', '--strict-mcp-config', '--disable-slash-commands', '--setting-sources', 'project', '--no-session-persistence']; inp = p
    try: r = subprocess.run(cmd, input=inp, capture_output=True, text=True, encoding='utf8', cwd=d, env=env, timeout=1150)
    except subprocess.TimeoutExpired: return k, '逾時'
    o = r.stdout
    if m.startswith('gemini'):
        o = next((json.loads(l)['result'].get('response', '') for l in reversed(o.split('\n')) if '"event":"result"' in l), '')
    if len(o) < 200: return k, '沒交卷 ' + (r.stdout[-400:] + r.stderr[-300:])
    open(f, 'w', encoding='utf8').write(o); return k, '好 %d 字' % len(o)
if __name__ == '__main__':
    if RND == 'show': print(len(TEXT), len(Q1)); print(LIST); sys.exit()
    with ThreadPoolExecutor(4) as e:
        for x in e.map(ask, WHO): print(*x, flush=True)
