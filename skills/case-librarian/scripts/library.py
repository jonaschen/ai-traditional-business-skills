#!/usr/bin/env python3
"""案例館：把案例學到的經驗做成一張張知識卡，用瀏覽器看和管理。只用 Python 內建模組。

  python3 library.py init   館藏資料夾            建立新的館藏
  python3 library.py serve  館藏資料夾            開啟管理畫面（只有這台電腦看得到）
  python3 library.py check  館藏資料夾            檢查要重查、缺來源、連結壞掉的卡
  python3 library.py index  館藏資料夾            重新產生 index.md
  python3 library.py export 館藏資料夾 輸出.html   匯出唯讀頁面，只放「可公開」的卡
"""
import argparse, datetime, json, re, secrets, sys, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TYPES = ['規定', '現場', '人', '市場', '做法', '故事']
SOURCES = ['查到原文', '媒體整理', '親眼看到', '本人說的', '別人轉述', '實測', '我們推論']
CONF = ['高', '中', '低']
LEVELS = ['可公開', '去識別後可用', '只限內部']
AI = ['答錯', '答不出來', '答得太籠統', '還沒考']
KEYS = ['id', 'title', 'type', 'place', 'trade', 'source', 'confidence', 'level', 'learned', 'review', 'case', 'ai_check', 'related', 'from']
LISTS = ('related', 'from')
ID = re.compile(r'[a-z0-9][a-z0-9-]{1,60}')
OFF = '_下架'
today = lambda: datetime.date.today().isoformat()


def parse(text):
    m = re.match(r'---\n(.*?)\n---\n?(.*)', text.replace('\r\n', '\n'), re.S)
    if not m:
        raise ValueError('開頭少了 --- 資料區')
    d = {}
    for line in m[1].split('\n'):
        if not line.strip():
            continue
        k, sep, v = line.partition(':')
        if not sep:
            raise ValueError(f'看不懂這一行：{line}')
        k, v = k.strip(), v.strip()
        d[k] = [x.strip() for x in v.strip('[]').split(',') if x.strip()] if k in LISTS else v
    d['body'] = m[2].strip()
    return d


def dump(d):
    one = lambda v: re.sub(r'\s+', ' ', str(v)).strip()
    out = ['---']
    for k in KEYS + [k for k in d if k not in KEYS and k not in ('body', 'mtime')]:
        v = d.get(k, [] if k in LISTS else '')
        out.append(f"{k}: [{', '.join(one(x) for x in v)}]" if k in LISTS else f'{k}: {one(v)}'.rstrip())
    return '\n'.join(out) + '\n---\n\n' + str(d.get('body', '')).replace('\r\n', '\n').strip() + '\n'


class Library:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        self.wiki, self.raw = self.root / 'wiki', self.root / 'raw'

    def need(self):
        if not self.wiki.is_dir():
            sys.exit(f'找不到館藏：{self.root}\n先執行：python3 library.py init "{self.root}"')

    def init(self):
        for p in (self.wiki, self.raw):
            p.mkdir(parents=True, exist_ok=True)
        for name, text in (('log.md', '# 館務日誌\n'), ('.gitignore', '*\n')):
            if not (self.root / name).exists():
                (self.root / name).write_text(text, encoding='utf-8')
        self.index()

    def cards(self, off=False):
        ok, bad = [], []
        for p in sorted((self.wiki / OFF if off else self.wiki).glob('*.md')):
            try:
                d = parse(p.read_text(encoding='utf-8'))
                if d.get('id') != p.stem:
                    raise ValueError(f"id 是「{d.get('id')}」，和檔名不同")
                d['mtime'] = str(p.stat().st_mtime_ns)
                for k in KEYS:
                    d.setdefault(k, [] if k in LISTS else '')
                ok.append(d)
            except (ValueError, UnicodeDecodeError) as e:
                bad.append({'file': p.name, 'why': str(e)})
        return ok, bad

    def raws(self):
        return sorted(str(p.relative_to(self.raw)) for p in self.raw.rglob('*') if p.is_file() and not p.name.startswith('.'))

    def problems(self):
        cards, bad = self.cards()
        ids = {c['id'] for c in cards}
        linked = {r for c in cards for r in c['related']}
        soon = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
        out = [{'kind': '讀不到', 'id': '', 'title': b['file'], 'why': b['why']} for b in bad]
        add = lambda kind, c, why: out.append({'kind': kind, 'id': c['id'], 'title': c['title'], 'why': why})
        for c in cards:
            if c['review'] and c['review'] < today():
                add('該重查', c, f"原定 {c['review']} 重查")
            elif c['review'] and c['review'] <= soon:
                add('快到期', c, f"{c['review']} 要重查")
            if c['type'] == '規定' and not c['review']:
                add('缺資料', c, '規定會變，要寫重查日期')
            if c['source'] not in ('實測', '我們推論', '親眼看到', '本人說的', '別人轉述') and 'http' not in c['body']:
                add('缺資料', c, '沒有附來源連結')
            for k, allow in (('type', TYPES), ('source', SOURCES), ('confidence', CONF), ('level', LEVELS)):
                if c[k] not in allow:
                    add('缺資料', c, f'{k} 要填：' + '、'.join(allow))
            if c['ai_check'] not in AI[:3]:
                add('還沒考 AI', c, '先問沒看過這張卡的 AI，它答得對就不用收')
            for r in c['related']:
                if r not in ids:
                    add('連結壞掉', c, f'找不到 {r}')
            if not c['related'] and c['id'] not in linked:
                add('沒有關聯', c, '沒有連到任何一張卡')
        used = {f for c in cards for f in c['from']}
        out += [{'kind': '還沒消化', 'id': '', 'title': f, 'why': '放在 raw/，還沒有做成知識卡'} for f in self.raws() if f not in used]
        return out

    def data(self):
        return {'name': self.root.name, 'cards': self.cards()[0], 'off': self.cards(True)[0], 'todo': self.problems(),
                'today': today(), 'opt': {'type': TYPES, 'source': SOURCES, 'confidence': CONF, 'level': LEVELS, 'ai_check': AI}}

    def index(self):
        cards, _ = self.cards()
        out = ['# 館藏目錄', '', '（由 library.py 自動產生，不要手改。回答問題前先讀這一頁，再打開需要的卡。）', '']
        for t in TYPES + sorted({c['type'] for c in cards} - set(TYPES)):
            group = [c for c in cards if c['type'] == t]
            if group:
                out += [f'## {t}', ''] + [f"- [{c['title']}](wiki/{c['id']}.md)｜{c['place'] or '不限地點'}｜把握{c['confidence']}｜{c['level']}"
                                         + (f"｜{c['review']} 重查" if c['review'] else '') for c in group] + ['']
        (self.root / 'index.md').write_text('\n'.join(out), encoding='utf-8')

    def log(self, what, c):
        with (self.root / 'log.md').open('a', encoding='utf-8') as f:
            f.write(f"\n## [{today()}] {what}｜{c['title']}（{c['id']}）\n")

    def path(self, i, off=False):
        if not isinstance(i, str) or not ID.fullmatch(i):
            raise ValueError('代號只能用小寫英文、數字和 -，至少兩個字')
        return (self.wiki / OFF if off else self.wiki) / f'{i}.md'

    def save(self, d, new):
        p = self.path(d.get('id'))
        if not str(d.get('title', '')).strip():
            raise ValueError('要寫標題')
        for k in LISTS:
            if not isinstance(d.get(k, []), list):
                raise ValueError(f'{k} 格式不對')
        if new and (p.exists() or self.path(d['id'], True).exists()):
            raise ValueError('這個代號已經用過了')
        if not new:
            if not p.exists():
                raise ValueError('這張卡已經不在架上，請重新整理')
            if str(p.stat().st_mtime_ns) != d.get('mtime'):
                raise ValueError('這張卡剛才被別人改過，請重新整理再改')
        p.write_text(dump(d), encoding='utf-8')
        self.log('新增' if new else '修改', d); self.index()

    def move(self, i, off):
        a, b = self.path(i, not off), self.path(i, off)
        if not a.exists() or b.exists():
            raise ValueError('找不到這張卡，請重新整理')
        d = parse(a.read_text(encoding='utf-8'))
        b.parent.mkdir(exist_ok=True); a.rename(b)
        self.log('下架' if off else '放回', d); self.index()


def page(data, token=''):
    js = lambda x: json.dumps(x, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    html = (Path(__file__).parent / 'library.html').read_text(encoding='utf-8')
    return html.replace('/*DATA*/null', js(data), 1).replace('/*TOKEN*/""', js(token), 1)


def serve(lib, port, show):
    token = secrets.token_urlsafe(24)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def send(self, code, body, kind='application/json'):
            b = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            for k, v in (('Content-Type', kind + '; charset=utf-8'), ('Content-Length', str(len(b))), ('Cache-Control', 'no-store'),
                         ('X-Frame-Options', 'DENY'), ('Referrer-Policy', 'no-referrer')):
                self.send_header(k, v)
            self.end_headers(); self.wfile.write(b)

        def local(self):  # 只接受本機網址，擋掉其他網站冒用
            return self.headers.get('Host') in (f'127.0.0.1:{port}', f'localhost:{port}')

        def do_GET(self):
            if not self.local():
                return self.send(403, {'error': '只能從這台電腦開啟'})
            if self.path == '/':
                return self.send(200, page(lib.data(), token), 'text/html')
            self.send(404, {'error': '沒有這一頁'})

        def do_POST(self):
            if not self.local() or not secrets.compare_digest(self.headers.get('X-Library-Token', '').encode(), token.encode()):
                return self.send(403, {'error': '畫面過期了，請重新整理'})
            try:
                n = int(self.headers.get('Content-Length', 0))
                if not 0 < n <= 1_000_000:
                    raise ValueError('內容太長')
                d = json.loads(self.rfile.read(n))
                if self.path == '/save': lib.save(d['card'], bool(d.get('new')))
                elif self.path == '/off': lib.move(d['id'], True)
                elif self.path == '/on': lib.move(d['id'], False)
                elif self.path != '/data': return self.send(404, {'error': '沒有這個動作'})
                self.send(200, lib.data())
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                self.send(400, {'error': str(e) or '資料格式不對'})

    try:
        s = ThreadingHTTPServer(('127.0.0.1', port), H)
    except OSError:
        sys.exit(f'{port} 已經有人在用，換一個：--port {port + 1}')
    url = f'http://127.0.0.1:{port}/'
    print(f'案例館已開啟：{url}\n只有這台電腦看得到。按 Ctrl+C 關閉。', flush=True)
    if show: webbrowser.open(url)
    try: s.serve_forever()
    except KeyboardInterrupt: print('\n已關閉')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=['init', 'serve', 'check', 'index', 'export'])
    a.add_argument('folder'); a.add_argument('out', nargs='?')
    a.add_argument('--port', type=int, default=8765); a.add_argument('--no-open', action='store_true')
    o = a.parse_args(); lib = Library(o.folder)
    if o.do == 'init':
        lib.init(); print(f'好了：{lib.root}'); return
    lib.need()
    if o.do == 'serve': serve(lib, o.port, not o.no_open)
    elif o.do == 'index': lib.index(); print('index.md 已更新')
    elif o.do == 'check':
        t = lib.problems()
        for x in t: print(f"{x['kind']}｜{x['title']}｜{x['why']}")
        print(f'共 {len(t)} 項要處理' if t else '沒有要處理的')
    else:
        if not o.out: sys.exit('要寫輸出檔名，例如 館藏.html')
        d = lib.data(); d['cards'] = [c for c in d['cards'] if c['level'] == '可公開']; keep = {c['id'] for c in d['cards']}
        for c in d['cards']:
            c.update(related=[r for r in c['related'] if r in keep], case='', mtime='', **{'from': []})
            c['body'] = re.sub(r'\[\[([a-z0-9-]+)\]\]', lambda m: m[0] if m[1] in keep else '（未公開的卡）', c['body'])
        d.update(off=[], todo=[], name='案例館', readonly=True)
        Path(o.out).write_text(page(d), encoding='utf-8'); print(f"已匯出 {len(d['cards'])} 張可公開的卡：{o.out}\n傳出去之前，請自己再看過一次。")


if __name__ == '__main__':
    main()
