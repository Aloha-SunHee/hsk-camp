import json, copy, re, sys
sys.path.insert(0, '/home/claude/work/px')
from new4 import N4
from new5 import N5
from new6 import N6
OLD = {s['id']: s for s in json.load(open('/home/claude/work/px/old.json'))}
MIN = {4: {'L': 20, 'R': 30, 'W': 25}, 5: {'L': 25, 'R': 35, 'W': 40}, 6: {'L': 30, 'R': 40, 'W': 45}}

def part(s, sec, title_start, typ=None):
    for p in s['sections'][sec]['parts']:
        if p['title'].startswith(title_start) and (typ is None or p['type'] == typ):
            return copy.deepcopy(p)
    raise KeyError((s['id'], sec, title_start, typ))
def group(s, gid):
    for sec in s['sections']:
        for p in sec['parts']:
            for g in p.get('groups', []):
                if g['id'] == gid: return copy.deepcopy(g)
    raise KeyError(gid)
def item(s, iid):
    for sec in s['sections']:
        for p in sec['parts']:
            for it in p.get('items', []):
                if it['id'] == iid: return copy.deepcopy(it)
    raise KeyError(iid)
def mc(q, opts, ans): return {'q': q, 'opts': opts, 'ans': ans}
def newgroup(script, items): return {'script': script, 'items': [mc(*x) for x in items]}
def P(typ, title, ko, items=None, groups=None, **kw):
    d = {'type': typ, 'title': title, 'ko': ko}; d.update(kw)
    if groups is not None: d['groups'] = groups
    else: d['items'] = items
    return d
def sentgroup(d):
    return {'passage': d['passage'], 'bank': d['bank'], 'items': [{'ans': a, 'old': f'X{i+1}'} for i, a in enumerate(d['ans'])]}
def clozegroup(d):
    return {'passage': d['passage'], 'items': [{'opts': o, 'ans': a, 'old': f'X{i+1}'} for i, (o, a) in enumerate(d['items'])]}
def porder(d): return {'porder': True, 'passage': '', 'bank': d['bank'], 'items': [{'ans': a} for a in d['ans']]}
def essay(d): x = dict(d); return x

def renumber(sections):
    n = 0
    for sec in sections:
        for p in sec['parts']:
            if 'groups' in p:
                for g in p['groups']:
                    for it in g['items']:
                        n += 1; new = f"{sec['key']}{n}"; old = it.pop('old', None) or it.get('id')
                        if old and g.get('passage'): g['passage'] = g['passage'].replace(f'（{old}）', f'（{new}）')
                        it['id'] = new
                    g['id'] = g['items'][0]['id']
            else:
                for it in p['items']:
                    n += 1; it['id'] = f"{sec['key']}{n}"
    return n

def build4(k):
    s = OLD['p4' + k]; N = N4[k]
    p2 = part(s, 0, '第二部分', 'lmc')['items'][:7]
    p3 = part(s, 0, '第三部分 (对话)', 'lmc')['items'][:7]
    mono = []
    for tid, q, opts, ans in N['mono']:
        t = item(s, tid); mono.append({'script': t['script'] + '\n问：' + q, 'opts': opts, 'ans': ans})
    lg = part(s, 0, '第三部分 (语段)', 'lgroup')['groups'] + [newgroup(N['newgroup']['script'], N['newgroup']['items'])]
    banks = [p for p in s['sections'][1]['parts'] if p['type'] == 'bank']
    for b in banks: b.pop('example', None)
    rmc = part(s, 1, '第三部分', 'rmc')['items'][:8]
    rg = part(s, 1, '第三部分 (长文)', 'rgroup')['groups']
    gid, q, opts, ans = N['extraR']
    for g in rg:
        if g['id'] == gid: g['items'].append(mc(q, opts, ans))
    pic = part(s, 2, '第', 'picture')['items']
    secs = [
     {'key': 'L', 'name': '听力', 'ko': '듣기', 'parts': [
       P('lmc', '第一部分', '대화를 듣고 질문에 알맞은 답을 고르세요.', p2 + p3),
       P('lmc', '第二部分 (一)', '한 단락을 듣고 질문에 알맞은 답을 고르세요.', mono),
       P('lgroup', '第二部分 (二)', '단락을 듣고 이어지는 질문에 답하세요.', groups=lg)]},
     {'key': 'R', 'name': '阅读', 'ko': '독해', 'parts': [
       P('bank', '第一部分 选词填空 (一)', '빈칸에 알맞은 단어를 고르세요. 보기 중 하나는 쓰이지 않는 오답입니다.', banks[0]['items'], bank=banks[0]['bank']),
       P('bank', '第一部分 选词填空 (二)', '빈칸에 알맞은 단어를 고르세요. 보기 중 하나는 쓰이지 않는 오답입니다.', banks[1]['items'], bank=banks[1]['bank']),
       P('rmc', '第二部分 (一)', '글을 읽고 질문에 알맞은 답을 고르세요.', rmc),
       P('rgroup', '第二部分 (二)', '글을 읽고 이어지는 질문에 답하세요.', groups=rg),
       P('sentfill', '第三部分 选句填空', '빈칸에 알맞은 문장을 고르세요.', groups=[sentgroup(d) for d in N['sent']])]},
     {'key': 'W', 'name': '书写', 'ko': '쓰기', 'parts': [
       P('picture', '第一部分 看图，用词造句', '그림(장면)을 보고 제시어를 사용해 한 문장을 쓰세요.', pic),
       P('essay', '第二部分 写短文', '80자 이상의 짧은 글을 쓰세요.', [dict(N['essay'], min=80, max=160)])]}]
    return secs

def trim_cloze(g, keep):
    for it in g['items'][keep:]:
        g['passage'] = g['passage'].replace(f"（{it['id']}）", it['opts']['ABCD'.index(it['ans'])])
    g['items'] = g['items'][:keep]; return g

def build5(k):
    s = OLD['p5' + k]; N = N5[k]
    l1 = part(s, 0, '第二部分 (对话)', 'lmc')['items']
    if k == 'a':
        dlg = [group(s, 'L31'), group(s, 'L35')]
        ex = {g: group(s, g) for g in ('L39', 'L41')}
        for gid, (q, o, a) in N['extra'].items(): ex[gid]['items'].append(mc(q, o, a))
        psg = [group(s, 'L33'), group(s, 'L37'), group(s, 'L43'), ex['L39'], ex['L41'], newgroup(N['psg'][0]['script'], N['psg'][0]['items'])]
        cz = [group(s, 'R46'), group(s, 'R49'), group(s, 'R53')]
    else:
        dlg = [group(s, 'L31'), group(s, 'L33')]
        pa, pb = [newgroup(d['script'], d['items']) for d in N['psg']]
        psg = [group(s, 'L35'), group(s, 'L37'), pa, group(s, 'L43'), pb, group(s, 'L39')]
        cz = [group(s, 'R46'), group(s, 'R49'), trim_cloze(group(s, 'R53'), 3)]
    dlg += [newgroup(d['script'], d['items']) for d in N['dlg']]
    rg = [group(s, g) for g in ('R71', 'R74', 'R83', 'R87')]
    secs = [
     {'key': 'L', 'name': '听力', 'ko': '듣기', 'parts': [
       P('lmc', '第一部分 (一)', '대화를 듣고 질문에 알맞은 답을 고르세요.', l1),
       P('lgroup', '第一部分 (二)', '대화를 듣고 이어지는 질문에 답하세요.', groups=dlg),
       P('lgroup', '第二部分', '단문을 듣고 이어지는 질문에 답하세요.', groups=psg)]},
     {'key': 'R', 'name': '阅读', 'ko': '독해', 'parts': [
       P('cloze', '第一部分', '빈칸에 들어갈 가장 알맞은 것을 고르세요.', groups=cz),
       P('sentfill', '第二部分 段落排序', 'A~E 다섯 문단을 순서대로 배열하세요. 칸마다 그 자리에 올 문단을 고릅니다.', groups=[porder(d) for d in N['porder']]),
       P('rgroup', '第三部分', '글을 읽고 질문에 답하세요.', groups=rg)]},
     {'key': 'W', 'name': '书写', 'ko': '쓰기', 'parts': [
       P('essay', '第一部分 看图写作', '네 장면을 보고 100자 이상의 이야기를 쓰세요.', [dict(N['essay1'], min=100, max=200)]),
       P('essay', '第二部分 话题作文', '주제에 맞게 200자 이상의 글을 쓰세요.', [dict(N['essay2'], min=200, max=320)])]}]
    return secs

def build6(k):
    s = OLD['p6' + k]; N = N6[k]
    l1 = part(s, 0, '第一部分', 'lmc')['items'][:8]
    yd = part(s, 0, '第三部分 语段', 'lgroup')['groups']
    iv = part(s, 0, '第二部分 采访', 'lgroup')['groups']
    for g in iv: g['items'] = g['items'][:4]
    sf = part(s, 1, '第三部分', 'sentfill')['groups']
    for g, d in zip(sf, N['distract']): g['bank']['F'] = d
    rg = part(s, 1, '第四部分', 'rgroup')['groups']
    secs = [
     {'key': 'L', 'name': '听力', 'ko': '듣기', 'parts': [
       P('lmc', '第一部分', '한 단락을 듣고 내용과 일치하는 것을 고르세요.', l1),
       P('lgroup', '第二部分', '단문을 듣고 이어지는 질문에 답하세요.', groups=yd),
       P('lgroup', '第三部分 采访', '인터뷰를 듣고 이어지는 질문에 답하세요.', groups=iv)]},
     {'key': 'R', 'name': '阅读', 'ko': '독해', 'parts': [
       P('cloze', '第一部分 选词填空', '빈칸에 들어갈 가장 알맞은 단어를 고르세요.', groups=[clozegroup(d) for d in N['cloze']]),
       P('sentfill', '第二部分 选句填空', '빈칸에 알맞은 문장을 고르세요. 보기 중 하나는 쓰이지 않는 오답입니다.', groups=sf),
       P('rgroup', '第三部分', '글을 읽고 질문에 답하세요.', groups=rg)]},
     {'key': 'W', 'name': '书写', 'ko': '쓰기', 'parts': [
       P('essay', '第一部分 应用文写作', '요구에 맞는 실용문을 150자 이상 쓰세요.', [dict(N['essay1'], min=150, max=260)]),
       P('essay', '第二部分 话题作文', '주제에 대한 자신의 의견을 300자 이상 쓰세요.', [dict(N['essay2'], min=300, max=450)])]}]
    return secs

TOTAL = {4: 70, 5: 72, 6: 82}
for lv, fn in ((4, build4), (5, build5), (6, build6)):
    for k, no in (('a', '1'), ('b', '2')):
        secs = fn(k)
        n = renumber(secs)
        assert n == TOTAL[lv], (lv, k, n)
        sid = f'e{lv}{k}'
        st = {'id': sid, 'level': lv, 'label': f'{no}회', 'title': f'HSK {lv}급 실전 모의고사 {no}회 (3.0)', 'corner': 'exam', 'minutes': MIN[lv], 'sections': secs}
        js = 'window.HSK_SETS = window.HSK_SETS || [];\nHSK_SETS.push(' + json.dumps(st, ensure_ascii=False, indent=1) + ');\n'
        open(f'/home/claude/hsk-camp/data/practice/{sid}.js', 'w').write(js)
        print(sid, n)
