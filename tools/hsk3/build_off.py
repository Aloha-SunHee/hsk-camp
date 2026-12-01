import json, re
W = '/home/claude/work'
SC = json.load(open(f'{W}/scripts.json'))
def answers(l):
    t = open(f'{W}/src/ans{l}.txt').read()
    return {int(n): v for n, v in re.findall(r'(\d+)．\s*([A-F])\b', t)}
def raw(l): return open(f'{W}/off/r{l}.txt').read()
def lay(l): return open(f'{W}/src/sj{l}.txt').read()
FOOT = re.compile(r'HSK（[四五六]级）样卷\s*-\s*\d+')
CJK = r'[一-鿿　-〿＀-￯“”‘’《》—…·]'
def tidy(s):
    s = FOOT.sub('', s)
    s = re.sub(r'\s*\n\s*', '', s)
    for _ in range(3): s = re.sub(rf'({CJK})\s+({CJK})', r'\1\2', s)
    s = re.sub(rf'({CJK})\s+(?=[\dA-Za-z])', r'\1', s); s = re.sub(rf'(?<=[\dA-Za-z℃%])\s+({CJK})', r'\1', s)
    return s.strip()
def flat(s): return re.sub(r'\s+', ' ', FOOT.sub(' ', s))
def opts4(flat_text, n):
    m = re.search(rf'(?<![\d～]){n}[．.]\s*A\s*(.+?)\s+B\s*(.+?)\s+C\s*(.+?)\s+D\s*(.+?)(?=\s+\d+[．.～]|\s+★|\s+第|\s+-{5}|\s+[一二三]、|\s*$)', flat_text)
    assert m, n
    return [re.sub(r'\s*[-—－]{3,}.*$','',tidy(x)) for x in m.groups()]
def section(t, a, b):
    i = t.index(a); j = t.index(b, i + len(a)); return t[i:j]
def paras(l, start, end):
    """layout 텍스트에서 문단 들여쓰기(2칸)를 살려 지문 추출"""
    t = lay(l); i = t.index(start); j = t.index(end, i)
    out = []
    for line in t[i:j].split('\n'):
        if not line.strip() or FOOT.search(line): continue
        ind = len(line) - len(line.lstrip(' '))
        if ind >= 1 and ind <= 6 and out: out.append('\n')
        out.append(line.strip() + ' ')
    return '\n'.join(tidy(p) for p in ''.join(out).split('\n'))

def listening(l, A, struct):
    """struct: list of (type, title, ko, [qnums...] or [[group qnums]...])"""
    items = {it['q'][0]: it for it in SC[str(l)]}
    t = flat(section(raw(l), '一、听', '下面是阅读部分'))
    parts = []
    for typ, title, ko, nums in struct:
        if typ == 'lmc':
            its = []
            for n in nums:
                s = items[n]['script']; its.append({'id': f'L{n}', 'script': s, 'opts': opts4(t, n), 'ans': A[n]})
            parts.append({'type': 'lmc', 'title': title, 'ko': ko, 'items': its})
        else:
            gs = []
            for g in nums:
                it = items[g[0]]; assert it['q'] == g, (g, it['q'])
                gs.append({'id': f'L{g[0]}', 'script': it['script'], 'items': [{'id': f'L{n}', 'q': it['questions'][str(n)], 'opts': opts4(t, n), 'ans': A[n]} for n in g]})
            parts.append({'type': 'lgroup', 'title': title, 'ko': ko, 'groups': gs})
    return {'key': 'L', 'name': '听力', 'ko': '듣기', 'parts': parts}

def wrap(l, sid, secs, mins):
    st = {'id': sid, 'level': l, 'label': '样卷', 'title': f'HSK {l}급 공식 样卷 (원본·실제 녹음)', 'corner': 'exam', 'official': True, 'minutes': mins, 'sections': secs}
    return 'window.HSK_SETS = window.HSK_SETS || [];\nHSK_SETS.push(' + json.dumps(st, ensure_ascii=False, indent=1) + ');\n'

def star_q(block):
    """'passage ★ q A.. B.. C.. D.. ★ q2 ...' -> passage, [(q,opts)]"""
    parts = block.split('★')
    qs = []
    for p in parts[1:]:
        m = re.match(r'\s*(.+?)\s+A\s*(.+?)\s+B\s*(.+?)\s+C\s*(.+?)\s+D\s*(.+?)\s*$', p)
        assert m, p[:60]
        qs.append((tidy(m.group(1)), [tidy(x) for x in m.groups()[1:]]))
    return parts[0], qs
def bankline(s, letters):
    pat = r'\s+'.join(rf'{L}\s*(.+?)' for L in letters) + r'\s*$'
    m = re.search(pat, s.strip()); assert m, s[:80]
    return {L: tidy(v) for L, v in zip(letters, m.groups())}
BL = re.compile(r'（\s*）')

def build4():
    A = answers(4)
    L = listening(4, A, [
        ('lmc', '第一部分', '대화를 듣고 질문에 알맞은 답을 고르세요.', list(range(1, 15))),
        ('lmc', '第二部分 (一)', '한 단락을 듣고 질문에 알맞은 답을 고르세요.', list(range(15, 20))),
        ('lgroup', '第二部分 (二)', '단락을 듣고 이어지는 질문에 답하세요.', [[20, 21], [22, 23], [24, 25], [26, 27], [28, 29], [30, 31, 32]])])
    r = raw(4)
    def bankpart(a, b, lo, hi, title):
        t = flat(section(r, a, b))
        bank = bankline(re.search(r'需排除。\s*(A .+?)\s+' + str(lo) + '．', t).group(1), 'ABCDEF')
        its = []
        for n in range(lo, hi + 1):
            m = re.search(rf'{n}．\s*(.+?)(?=\s+{n+1}．|\s*$)', t); s = m.group(1)
            s = BL.sub('（　　）', s); s = re.sub(r'\s+B：', '\nB：', s)
            its.append({'id': f'R{n}', 'text': '\n'.join(tidy(x).replace('（）', '（　　）') for x in s.split('\n')), 'ans': A[n]})
        return {'type': 'bank', 'title': title, 'ko': '빈칸에 알맞은 단어를 고르세요. 보기 중 하나는 쓰이지 않는 오답입니다.', 'bank': bank, 'items': its}
    b1 = bankpart('第 33～37 题', '第 38～42 题', 33, 37, '第一部分 选词填空 (一)')
    b2 = bankpart('第 38～42 题', '第 二 部 分', 38, 42, '第一部分 选词填空 (二)')
    t = flat(section(r, '第 43～57 题', '第 三 部 分'))
    rmc = []
    for n in range(43, 51):
        blk = re.search(rf'(?<!\d){n}．\s*(.+?)(?=\s+{n+1}[．～])', t).group(1)
        p, qs = star_q(blk); rmc.append({'id': f'R{n}', 'passage': tidy(p), 'q': '★ ' + qs[0][0], 'opts': qs[0][1], 'ans': A[n]})
    rg = []
    for lo, hi, nxt in ((51, 52, '53～54'), (53, 54, '55～57'), (55, 57, None)):
        blk = re.search(rf'{lo}～{hi}．\s*(.+?)' + (rf'(?=\s+{nxt}．)' if nxt else r'\s*$'), t).group(1)
        p, qs = star_q(blk); assert len(qs) == hi - lo + 1
        rg.append({'id': f'R{lo}', 'passage': tidy(p), 'items': [{'id': f'R{n}', 'q': '★ ' + q, 'opts': o, 'ans': A[n]} for n, (q, o) in zip(range(lo, hi + 1), qs)]})
    t = flat(section(r, '第 58～64 题', '下面是写作部分'))
    sf = []
    for lo, hi, letters in ((58, 60, 'ABC'), (61, 64, 'ABCD')):
        m = re.search(rf'{lo}～{hi}．\s*(.+?)\s+(A .+?)(?=\s+61～64．|\s+-{5}|\s*$)', t)
        pas, bk = m.group(1), m.group(2)
        pas = re.sub(r'（(\d+)）', r'（R\1）', tidy(pas))
        sf.append({'id': f'R{lo}', 'passage': pas, 'bank': bankline(bk, letters), 'items': [{'id': f'R{n}', 'ans': A[n]} for n in range(lo, hi + 1)]})
    R = {'key': 'R', 'name': '阅读', 'ko': '독해', 'parts': [b1, b2,
        {'type': 'rmc', 'title': '第二部分 (一)', 'ko': '글을 읽고 질문에 알맞은 답을 고르세요.', 'items': rmc},
        {'type': 'rgroup', 'title': '第二部分 (二)', 'ko': '글을 읽고 이어지는 질문에 답하세요.', 'groups': rg},
        {'type': 'sentfill', 'title': '第三部分 选句填空', 'ko': '빈칸에 알맞은 문장을 고르세요.', 'groups': sf}]}
    samples = {65: '您好，请问能用信用卡结账吗？', 66: '他画了一幅美丽的风景画。', 67: '小张，去把这些文件复印一下。', 68: '我的妹妹是一个活泼可爱的小姑娘。', 69: '她今天要拍工作照，所以穿得很正式。'}
    words = {65: '结账', 66: '幅', 67: '文件', 68: '活泼', 69: '正式'}
    Wt = {'key': 'W', 'name': '书写', 'ko': '쓰기', 'parts': [
        {'type': 'picture', 'title': '第一部分 看图，用词造句', 'ko': '사진을 보고 제시어를 사용해 한 문장을 쓰세요.', 'items': [{'id': f'W{n}', 'word': words[n], 'img': f'img/o4-W{n}.jpg', 'scene': '', 'sample': samples[n]} for n in range(65, 70)]},
        {'type': 'essay', 'title': '第二部分 写短文', 'ko': '80자 이상의 짧은 글을 쓰세요.', 'items': [{'id': 'W70', 'sample': '我最难忘的一次旅行是去年夏天和家人一起去济州岛。我们在海边住了三天，每天早上去海边散步，看日出。有一天，我们租了自行车，沿着海岸线骑了一整天，路上的风景美极了。晚上，我们一边吃海鲜，一边聊天，大家都很开心。这次旅行让我感到家人在一起的时光特别珍贵，我一直都忘不了。', 'prompt': '请写一篇不少于80字的短文，介绍一下你最难忘的一次旅行。', 'min': 80, 'max': 160}]}]}
    return wrap(4, 'o4', [L, R, Wt], {'L': 20, 'R': 30, 'W': 25})

def qopts(t, n):
    m = re.search(rf'(?<![\d～]){n}[．.]\s*(.+?)\s+A\s*(.+?)\s+B\s*(.+?)\s+C\s*(.+?)\s+D\s*(.+?)(?=\s+\d+[．.～]|\s+第|\s+-{3}|\s*$)', t)
    assert m, n
    return tidy(m.group(1)), [re.sub(r'\s*[-—－]{3,}.*$','',tidy(x)) for x in m.groups()[1:]]
def blanks(p, lo, hi):
    for n in range(lo, hi + 1): p = re.sub(rf'(?<!\d){n}(?!\d)', f'（R{n}）', p, count=1)
    return p
def porder_bank(r, a, b):
    t = section(r, a, b); cur = None; out = {}
    for line in t.split('\n')[1:]:
        if FOOT.search(line) or '→' in line: continue
        m = re.match(r'^\s*([A-E])\s+(.*)$', line)
        if m: cur = m.group(1); out[cur] = m.group(2)
        elif cur: out[cur] += line
    return {k: tidy(v) for k, v in out.items()}

def build5():
    A = answers(5)
    L = listening(5, A, [
        ('lmc', '第一部分 (一)', '대화를 듣고 질문에 알맞은 답을 고르세요.', list(range(1, 11))),
        ('lgroup', '第一部分 (二)', '대화를 듣고 이어지는 질문에 답하세요.', [[11, 12], [13, 14], [15, 16], [17, 18, 19]]),
        ('lgroup', '第二部分', '단문을 듣고 이어지는 질문에 답하세요.', [[20, 21], [22, 23], [24, 25, 26], [27, 28, 29], [30, 31, 32], [33, 34, 35]])])
    r = raw(5); t = flat(section(r, '二、阅', '下面是写作部分'))
    cz = []
    for lo, hi, end in ((36, 38, '36．A'), (39, 41, '39．A'), (42, 45, '42．A')):
        p = paras(5, f'{lo}～{hi}．', end).replace(f'{lo}～{hi}．', '').strip()
        cz.append({'id': f'R{lo}', 'passage': blanks(p, lo, hi), 'items': [{'id': f'R{n}', 'opts': opts4(t, n), 'ans': A[n]} for n in range(lo, hi + 1)]})
    po = []
    for lo, a, b in ((46, '46～50．', '46．'), (51, '51～55．', '51．')):
        po.append({'id': f'R{lo}', 'porder': True, 'passage': '', 'bank': porder_bank(r, a, b), 'items': [{'id': f'R{n}', 'ans': A[n]} for n in range(lo, lo + 5)]})
    rg = []
    for lo, hi in ((56, 58), (59, 62), (63, 66), (67, 70)):
        p = paras(5, f'{lo}～{hi}．', f'{lo}．').replace(f'{lo}～{hi}．', '').strip()
        its = []
        for n in range(lo, hi + 1):
            q, o = qopts(t, n); its.append({'id': f'R{n}', 'q': q, 'opts': o, 'ans': A[n]})
        rg.append({'id': f'R{lo}', 'passage': p, 'items': its})
    rg[2]['passage'] = rg[2]['passage'].replace('“学而知不足”', '【学而知不足】')
    rg[2]['items'][0]['q'] = '第一段中画线部分（【 】 표시）的意思最可能是：'
    R = {'key': 'R', 'name': '阅读', 'ko': '독해', 'parts': [
        {'type': 'cloze', 'title': '第一部分', 'ko': '빈칸에 들어갈 가장 알맞은 것을 고르세요.', 'groups': cz},
        {'type': 'sentfill', 'title': '第二部分 段落排序', 'ko': 'A~E 다섯 문단을 순서대로 배열하세요. 칸마다 그 자리에 올 문단을 고릅니다.', 'groups': po},
        {'type': 'rgroup', 'title': '第三部分', 'ko': '글을 읽고 질문에 답하세요.', 'groups': rg}]}
    Wt = {'key': 'W', 'name': '书写', 'ko': '쓰기', 'parts': [
        {'type': 'essay', 'title': '第一部分 看图写作', 'ko': '네 장면을 보고 100자 이상의 이야기를 쓰세요.', 'items': [{'id': 'W71', 'sample': '星期六，李明和几个好朋友一起去公园踢足球。大家踢得正高兴的时候，李明一脚把球踢得太高，球飞到了旁边的一棵大树上，卡在树枝中间下不来了。大家想了很多办法，跳起来够、用树枝打，都没有成功。这时，个子最高的小王想了一个好主意：他让李明站在自己的肩膀上，其他人在下面扶着。李明小心地伸出手，终于把球拿了下来。大家高兴地欢呼起来，觉得只要团结合作，就没有解决不了的问题。', 'prompt': '请根据下面四张图，写一篇不少于100字的作文，写出发生在李明和伙伴们身上的故事。', 'img': 'img/o5-W71.jpg', 'min': 100, 'max': 200}]},
        {'type': 'essay', 'title': '第二部分 话题作文', 'ko': '주제에 맞게 200자 이상의 글을 쓰세요.', 'items': [{'id': 'W72', 'sample': '我从小就害怕在很多人面前说话，每次老师让我回答问题，我都会脸红。上大学以后，我决定改变自己，报名参加了学校的中文演讲比赛。\n准备比赛的那一个月，我每天都对着镜子练习，还请室友当我的观众。可是比赛那天，我还是非常紧张，讲到一半突然忘了词，在台上站了好几秒。最后，我虽然坚持讲完了，但只得了第八名。\n刚开始我很失望，可是后来我发现，这次尝试让我收获了很多。我知道了自己的问题在哪儿，也不再那么害怕上台了。现在，我已经能在课堂上主动发言了。\n这次经历让我明白，尝试不一定会成功，但如果不去试一试，就永远不会知道自己能做到什么。', 'prompt': '尝试可能会成功，也可能会失败，但不去试一试就永远不会成功。请写一篇不少于200字的作文，分享你曾经做过的一次尝试，以及你尝试后的感受。', 'min': 200, 'max': 320}]}]}
    return wrap(5, 'o5', [L, R, Wt], {'L': 25, 'R': 35, 'W': 40})

def letter_lines(r, a, b, letters):
    t = section(r, a, b); out = {}; cur = None
    for line in t.split('\n'):
        if FOOT.search(line): continue
        m = re.match(r'^\s*([%s])\s+(.*)$' % letters, line)
        if m and m.group(1) not in out: cur = m.group(1); out[cur] = m.group(2)
        elif cur and line.strip() and not re.match(r'^\s*\d+[～.．]', line): out[cur] += line
    return {k: tidy(v) for k, v in out.items()}

def build6():
    A = answers(6)
    L = listening(6, A, [
        ('lmc', '第一部分', '한 단락을 듣고 내용과 일치하는 것을 고르세요.', list(range(1, 9))),
        ('lgroup', '第二部分', '단문을 듣고 이어지는 질문에 답하세요.', [[9, 10, 11], [12, 13, 14], [15, 16, 17], [18, 19, 20, 21], [22, 23, 24, 25], [26, 27, 28]]),
        ('lgroup', '第三部分 采访', '인터뷰를 듣고 이어지는 질문에 답하세요.', [[29, 30, 31, 32], [33, 34, 35, 36], [37, 38, 39, 40]])])
    for it in L['parts'][0]['items']: it['script'] = it['script']
    r = raw(6); t = flat(section(r, '二、阅', '下面是写作部分'))
    cz = []
    for lo, hi in ((41, 45), (46, 50)):
        p = paras(6, f'{lo}～{hi}.', f'{lo}.   A').replace(f'{lo}～{hi}.', '').strip()
        cz.append({'id': f'R{lo}', 'passage': blanks(p, lo, hi), 'items': [{'id': f'R{n}', 'opts': opts4(t, n), 'ans': A[n]} for n in range(lo, hi + 1)]})
    sf = []
    for lo, hi, a, b, first in ((51, 55, '51～55.', '56～60.', '   A 停着'), (56, 60, '56～60.', '第三部分', '   A 迎春花')):
        bank = letter_lines(r, a, b, 'A-F')
        p = paras(6, a, first).replace(a, '').strip()
        sf.append({'id': f'R{lo}', 'passage': re.sub(r'（(\d+)）', r'（R\1）', p), 'bank': bank, 'items': [{'id': f'R{n}', 'ans': A[n]} for n in range(lo, hi + 1)]})
    rg = []
    for lo, hi in ((61, 64), (65, 68), (69, 72), (73, 76), (77, 80)):
        p = paras(6, f'{lo}～{hi}.', f'{lo}．').replace(f'{lo}～{hi}.', '').strip()
        its = []
        for n in range(lo, hi + 1):
            q, o = qopts(t, n); its.append({'id': f'R{n}', 'q': q, 'opts': o, 'ans': A[n]})
        rg.append({'id': f'R{lo}', 'passage': p, 'items': its})
    g = rg[4]; assert '这也增强了玩家的沉浸感' in g['passage']
    g['passage'] = g['passage'].replace('这也增强了玩家的沉浸感', '【这也增强了玩家的沉浸感】')
    g['items'][1]['q'] = '第四段中的画线部分（【 】 표시）与下列哪种说法意思最接近？'
    R = {'key': 'R', 'name': '阅读', 'ko': '독해', 'parts': [
        {'type': 'cloze', 'title': '第一部分 选词填空', 'ko': '빈칸에 들어갈 가장 알맞은 단어를 고르세요.', 'groups': cz},
        {'type': 'sentfill', 'title': '第二部分 选句填空', 'ko': '빈칸에 알맞은 문장을 고르세요. 보기 중 하나는 쓰이지 않는 오답입니다.', 'groups': sf},
        {'type': 'rgroup', 'title': '第三部分', 'ko': '글을 읽고 질문에 답하세요.', 'groups': rg}]}
    Wt = {'key': 'W', 'name': '书写', 'ko': '쓰기', 'parts': [
        {'type': 'essay', 'title': '第一部分 应用文写作', 'ko': '요구에 맞는 실용문을 150자 이상 쓰세요.', 'items': [{'id': 'W81', 'sample': '【合租】市中心两居室，诚找室友一名\n本人在附近一家公司上班，现租下阳光小区一套两居室，诚找一名室友合租。\n房间介绍：房子在8楼，有电梯，面积约80平方米。出租的是一间朝南的卧室，约15平方米，有双人床、衣柜和书桌，空调、暖气齐全。客厅、厨房、卫生间共用，冰箱、洗衣机、微波炉等家电都有，可拎包入住。小区离地铁站步行5分钟，附近有超市和医院，生活非常方便。\n租金：每月2000元，水电费、网费两人平摊。\n对室友的要求：最好是上班族，作息规律，爱干净，不吸烟，不养宠物，性格好相处。\n有意者请联系：王小姐，电话138××××1234（晚上7点以后）。', 'prompt': '你租了一套两居室的房子，现在需要在网上发布一则信息，找一名室友跟你合租，发布的内容包括你对室友的要求、房间设施的介绍等。请根据要求，写一则招租信息，字数不少于150字。', 'min': 150, 'max': 260}]},
        {'type': 'essay', 'title': '第二部分 话题作文', 'ko': '주제에 대한 자신의 의견을 300자 이상 쓰세요.', 'items': [{'id': 'W82', 'sample': '科学的发展到底会促进还是抑制人的全面发展？我认为，从总体上看，科学发展是促进人的全面发展的，但前提是人们要学会正确地使用科技。\n首先，科技为人的发展提供了更多机会。过去，一个人想学习外语、音乐或者编程，往往需要花很多钱请老师；现在，只要有一部手机，就能免费观看世界名校的课程。知识不再只属于少数人，每个人都有机会发展自己的兴趣和能力。\n其次，科技把人从大量重复的劳动中解放了出来。洗衣机、扫地机器人、人工智能等节省了我们的时间，让我们能把更多精力放在学习、运动和陪伴家人上，生活变得更加丰富。\n当然，我们也要看到科技带来的问题。有的人整天沉迷于手机游戏和短视频，不爱运动，也很少和身边的人交流；有的人遇到问题就上网找答案，独立思考的能力越来越差。但这些问题并不是科技本身造成的，而是因为人们没有控制好使用科技的方式。\n因此，我认为科学发展本身是推动人类进步的力量。只要我们能合理安排时间，把科技当作工具而不是依赖，它就能帮助我们成为更全面、更优秀的人。', 'prompt': '科技极大地改变了我们的生活方式，你觉得科学发展是会促进还是抑制人的全面发展？请就这个话题谈谈你的观点，字数不少于300字。', 'min': 300, 'max': 450}]}]}
    return wrap(6, 'o6', [L, R, Wt], {'L': 30, 'R': 40, 'W': 45})

if __name__ == '__main__':
    import sys
    for l, f in ((4, build4), (5, build5)) + ((6, globals()['build6']),) if 'build6' in globals() else ((4, build4), (5, build5)):
        open(f'/home/claude/hsk-camp/data/practice/o{l}.js', 'w').write(f())
