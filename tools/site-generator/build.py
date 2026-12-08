# -*- coding: utf-8 -*-
"""주차119 정적 사이트 생성기.   실행:  python3 build.py   →  dist/ 폴더가 그대로 배포본입니다."""
import hashlib, html, json, os, shutil, datetime
import config as C
from content import (REGIONS, REGION_ORDER, TYPES, TYPE_SERVICE, SERVICES, SERVICE_ORDER,
                     PROCESS, PRICE_FACTORS, HOME_FAQ)
from local import AREAS, SV
from know import BY_SERVICE, COMMON, REGION_TOPIC
from guide import DEEP, GUIDES, PHOTO_GUIDE
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, "..", ".."))
PUBLIC = os.path.join(REPO, "public")
DATA = {"pages": {}}
TODAY = datetime.date.today().isoformat()
TEL = C.PHONE.replace("-", "")
E = html.escape
PAGES = []  # (path, priority)


# ------------------------------------------------------------------ helpers
def josa(word, pair):
    """pair='은는' / '이가' / '을를' / '과와' / '으로로'"""
    ch = word[-1]
    code = ord(ch) - 0xAC00
    has = 0 <= code < 11172 and code % 28 != 0
    if pair == "으로로":
        return word + ("로" if (not has or code % 28 == 8) else "으로")
    return word + (pair[0] if has else pair[1])


def pick(key, seq):
    h = int(hashlib.md5(key.encode()).hexdigest(), 16)
    return seq[h % len(seq)]


def rotate(key, seq):
    h = int(hashlib.md5(key.encode()).hexdigest(), 16) % len(seq)
    return seq[h:] + seq[:h]


def url(path):
    return C.SITE_URL + ("" if path == "/" else path)


def p_home(): return "/"
def p_service(s): return f"/service/{s}"
def p_region(r): return f"/area/{r}"
def p_district(r, d): return f"/area/{r}/{d}"
def p_ds(r, d, s): return f"/area/{r}/{d}/{s}"


ICONS = {
    "line": '<svg viewBox="0 0 48 48" aria-hidden="true"><rect x="6" y="8" width="4" height="32" rx="1"/><rect x="22" y="8" width="4" height="32" rx="1"/><rect x="38" y="8" width="4" height="32" rx="1"/><rect x="6" y="38" width="36" height="3" rx="1"/></svg>',
    "stopper": '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M6 34h36v4H6z"/><path d="M10 34c0-5 3-8 7-8h14c4 0 7 3 7 8z"/><rect x="14" y="28" width="4" height="3" fill="#111"/><rect x="30" y="28" width="4" height="3" fill="#111"/></svg>',
    "post": '<svg viewBox="0 0 48 48" aria-hidden="true"><rect x="20" y="6" width="8" height="32" rx="4"/><rect x="20" y="12" width="8" height="3" fill="#fff"/><rect x="20" y="20" width="8" height="3" fill="#fff"/><rect x="14" y="38" width="20" height="4" rx="1"/></svg>',
    "bollard": '<svg viewBox="0 0 48 48" aria-hidden="true"><rect x="10" y="10" width="8" height="30" rx="4"/><rect x="30" y="10" width="8" height="30" rx="4"/><rect x="6" y="40" width="36" height="3" rx="1"/></svg>',
    "phone": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg>',
}


def logo_html():
    if C.LOGO_FILE:
        return f'<img src="/images/{E(C.LOGO_FILE)}" alt="{E(C.BRAND)} 로고" width="36" height="36">'
    return '<span class="logo-mark" aria-hidden="true">P</span>'


def call_btn(label="전화 상담", cls="btn btn-call"):
    return f'<a class="{cls}" href="tel:{TEL}">{ICONS["phone"]}<span>{E(label)} {E(C.PHONE)}</span></a>'


SMS_BODY = "[주차119 사진 견적]\n현장 위치: \n작업 내용: \n주차면·수량: \n(현장 사진 3장 첨부)"


def sms_btn(label="문자로 사진 견적", cls="btn btn-sms"):
    return (f'<a class="{cls}" href="sms:{TEL}?&body={quote(SMS_BODY)}">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H8l-4 4V6a2 2 0 0 1 2-2z"/></svg>'
            f'<span>{E(label)}</span></a>')


def updated_html():
    return f'<p class="updated">최종 수정 {TODAY} · {E(C.BRAND)} 시공팀</p>'


def breadcrumb(items):
    """items: [(name, path)]"""
    lis = []
    for i, (name, path) in enumerate(items):
        if i == len(items) - 1:
            lis.append(f'<li aria-current="page">{E(name)}</li>')
        else:
            lis.append(f'<li><a href="{path}">{E(name)}</a></li>')
    vis = f'<nav class="crumb" aria-label="현재 위치"><ol>{"".join(lis)}</ol></nav>'
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": url(p)}
                              for i, (n, p) in enumerate(items)]}
    return vis, ld


def faq_html(faqs, title="자주 묻는 질문"):
    qa = "".join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faqs)
    ld = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": q,
                          "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}
    return f'<section class="sec"><div class="wrap"><h2>{E(title)}</h2><div class="faq">{qa}</div></div></section>', ld


def process_html(title="시공 진행 절차"):
    steps = "".join(f'<li><b>{E(t)}</b><span>{E(d)}</span></li>' for t, d in PROCESS)
    return f'<section class="sec alt"><div class="wrap"><h2>{E(title)}</h2><ol class="steps">{steps}</ol></div></section>'


def price_html(prefix=""):
    rows = "".join(f'<li><b>{E(t)}</b><span>{E(d)}</span></li>' for t, d in PRICE_FACTORS)
    return (f'<section class="sec"><div class="wrap"><h2>{E(prefix)}견적은 이렇게 정해집니다</h2>'
            f'<ul class="factors">{rows}</ul>'
            f'<p class="note">현장 사진(전체 모습, 바닥 상태, 기존 라인·시설물)을 보내주시면 대략적인 견적을 더 빠르게 안내해 드립니다.</p></div></section>')


def works_html(service=None, region=None, district=None, title="시공 사례"):
    items = []
    for w in C.WORKS:
        if service and w.get("service") != service:
            continue
        if region and w.get("region") != region:
            continue
        if district and w.get("district") != district:
            continue
        items.append(w)
    if not items:
        return ""
    cards = "".join(
        f'<figure class="work"><img src="/images/works/{E(w["file"])}" alt="{E(w.get("alt") or w.get("title",""))}" loading="lazy" width="600" height="450">'
        f'<figcaption><b>{E(w.get("title",""))}</b>{("<span>"+E(w["desc"])+"</span>") if w.get("desc") else ""}</figcaption></figure>'
        for w in items[:8])
    return f'<section class="sec"><div class="wrap"><h2>{E(title)}</h2><div class="works">{cards}</div></div></section>'


def cta_html(text):
    steps = "".join(f'<li><b>{E(t)}</b><span>{E(d)}</span></li>' for t, d in PHOTO_GUIDE)
    return (f'<section class="cta"><div class="wrap"><h2>{E(text)}</h2>'
            f'<p>사진 3장만 문자로 보내주시면 작업 방법과 예상 견적을 안내해 드립니다.</p>'
            f'<ol class="photo-steps">{steps}</ol>'
            f'<div class="cta-btns">{call_btn("시공 문의", "btn btn-call big")}{sms_btn("문자로 사진 보내기", "btn btn-sms big")}</div>'
            f'<p class="hours">상담 시간 {E(C.HOURS)}</p></div></section>')


def table_html(head, rows):
    th = "".join(f"<th scope=\"col\">{E(h)}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def deep_html(s):
    d = DEEP[s]
    sv = SERVICES[s]
    out = [f'<section class="sec alt"><div class="wrap"><h2>이럴 때 {E(josa(sv["name"], "이가"))} 필요해요</h2><ul class="checks">'
           + "".join(f"<li>{E(w)}</li>" for w in d["when"]) + "</ul></div></section>"]
    out.append(f'<section class="sec"><div class="wrap"><h2>{E(d["compare_title"])}</h2>{table_html(d["compare_head"], d["compare"])}'
               f'<p class="note">{E(d["compare_note"])}</p></div></section>')
    if d.get("spec"):
        more = ""
        g = next((k for k, v in GUIDES.items() if v["service"] == s), None)
        if g:
            more = f' <a href="/guide/{g}">자세히 보기</a>'
        out.append(f'<section class="sec alt"><div class="wrap"><h2>{E(d["spec_title"])}</h2>{table_html(d["spec_head"], d["spec"])}'
                   f'<p class="note">{E(d["spec_note"])}{more}</p></div></section>')
    rows = "".join(f'<li><b>{E(t)}</b><span>{E(x)}</span></li>' for t, x in d["method"])
    colors = f'<p class="para mt">{E(d["colors"])}</p>' if d.get("colors") else ""
    out.append(f'<section class="sec"><div class="wrap"><h2>{E(d["method_title"])}</h2><ul class="items">{rows}</ul>{colors}</div></section>')
    return "\n".join(out)


def build_guide(slug):
    g = GUIDES[slug]
    sv = SERVICES[g["service"]]
    path = f"/guide/{slug}"
    crumb, crumb_ld = breadcrumb([("홈", "/"), (g["h1"], path)])
    h, a, b, rows = g["table"]
    secs = "".join(f'<h2>{E(t)}</h2><p>{E(x)}</p>' for t, x in g["sections"])
    body = f'''
{crumb}
<section class="hero small"><div class="wrap">
  <p class="eyebrow">{E(C.BRAND)} 시공 가이드</p>
  <h1>{E(g["h1"])}</h1>
  <p class="lead">{E(g["desc"])}</p>
  <div class="hero-btns">{call_btn()}{sms_btn()}</div>
</div></section>
<section class="sec"><div class="wrap prose">
{table_html((h, a, b), rows)}
{secs}
<p class="para mt"><a href="{p_service(g["service"])}">{E(sv["name"])} 시공 안내 보기 →</a></p>
{updated_html()}
</div></section>
{cta_html(sv["name"] + " 상담")}
'''
    art = {"@context": "https://schema.org", "@type": "Article", "headline": g["h1"], "description": g["desc"],
           "dateModified": TODAY, "author": {"@type": "Organization", "name": C.BRAND},
           "publisher": {"@id": url("/#business")}, "mainEntityOfPage": url(path)}
    layout(path, g["title"] + " | " + C.BRAND, g["desc"], body, [crumb_ld, art], "0.6")


def business_ld():
    ld = {"@context": "https://schema.org", "@type": "HomeAndConstructionBusiness",
          "@id": url("/#business"), "name": C.BRAND, "alternateName": C.BRAND_EN,
          "url": url("/"), "telephone": C.PHONE,
          "image": url("/og.png"),
          "description": "주차라인 도색, 카스토퍼·차선규제봉·볼라드 설치 등 주차장 시설물 시공",
          "areaServed": [REGIONS[r]["full"] for r in REGION_ORDER]}
    if C.ADDRESS:
        ld["address"] = {"@type": "PostalAddress", "streetAddress": C.ADDRESS, "addressCountry": "KR"}
    if C.EMAIL:
        ld["email"] = C.EMAIL
    same = [u for u in (C.BLOG_URL, C.PLACE_URL, C.KAKAO_URL) if u]
    if same:
        ld["sameAs"] = same
    return ld


def service_ld(name, area_name, path):
    return {"@context": "https://schema.org", "@type": "Service", "name": name,
            "serviceType": name, "url": url(path),
            "provider": {"@id": url("/#business")},
            "areaServed": {"@type": "Place", "name": area_name}}


# ------------------------------------------------------------------ layout
def chrome():
    """헤더·푸터 HTML (Next.js layout.tsx 에서 그대로 사용)"""
    nav = "".join(f'<li><a href="{p_service(s)}">{E(SERVICES[s]["nav"])}</a></li>' for s in SERVICE_ORDER)
    regions_nav = "".join(f'<li><a href="{p_region(r)}">{E(REGIONS[r]["name"])}</a></li>' for r in REGION_ORDER)
    foot_info = []
    for label, val in (("상호", C.BRAND), ("대표", C.CEO), ("사업자등록번호", C.BIZ_NO),
                       ("주소", C.ADDRESS), ("이메일", C.EMAIL), ("상담시간", C.HOURS)):
        if val:
            foot_info.append(f'<span>{label} {E(val)}</span>')
    links = []
    for label, u in (("네이버 블로그", C.BLOG_URL), ("네이버 플레이스", C.PLACE_URL), ("카카오톡 상담", C.KAKAO_URL)):
        if u:
            links.append(f'<a href="{E(u)}" rel="noopener" target="_blank">{label}</a>')
    header = f'''<div class="wrap bar">
    <a class="brand" href="/">{logo_html()}<span>{E(C.BRAND)}</span></a>
    <a class="top-call" href="tel:{TEL}">{ICONS["phone"]}<span>{E(C.PHONE)}</span></a>
  </div>
  <nav class="gnb" aria-label="주요 메뉴"><ul class="wrap"><li><a href="/">홈</a></li>{nav}</ul></nav>'''
    footer = f'''<div class="wrap">
    <p class="foot-brand">{E(C.BRAND)} <small>{E(C.BRAND_EN)}</small></p>
    <p>주차라인 도색 · 카스토퍼 설치 · 차선규제봉 설치 · 볼라드 설치</p>
    <ul class="foot-regions">{regions_nav}</ul>
    <p class="foot-info">{" ".join(foot_info)}</p>
    <p class="foot-info"><span>전화 <a href="tel:{TEL}">{E(C.PHONE)}</a></span> {" ".join(links)}</p>
    <p class="foot-links"><a href="/guide/parking-space-size">주차구획 크기 기준</a> · <a href="/guide/bollard-standard">볼라드 설치 기준</a> · <a href="/privacy">개인정보처리방침</a></p>
    <p class="copy">© {datetime.date.today().year} {E(C.BRAND)}. All rights reserved.</p>
  </div>'''
    floatc = (f'<div class="float-bar"><a class="float-call" href="tel:{TEL}" aria-label="{E(C.BRAND)} 전화 상담">{ICONS["phone"]}<span>전화 상담</span></a>'
              f'{sms_btn("문자 견적", "float-sms")}</div>')
    return header, footer, floatc


def fit80(desc):
    """네이버 권장: 설명문 80자 이내"""
    if len(desc) <= 80:
        return desc
    short = desc.replace(f" 상담 {C.PHONE}", "").replace(f". 상담 {C.PHONE}", ".").replace(f" {C.PHONE}", "")
    if len(short) <= 80:
        return short
    return short[:79].rsplit(" ", 1)[0] + "…"


def layout(path, title, desc, body, lds, priority="0.5"):
    desc = fit80(desc)
    DATA["pages"][path] = {"title": title, "description": desc, "body": body.strip(),
                           "ld": lds, "priority": float(priority)}
    PAGES.append((path, priority, title))


def service_cards(link_fn, heading_tag="h3"):
    out = []
    for s in SERVICE_ORDER:
        sv = SERVICES[s]
        out.append(f'<a class="card" href="{link_fn(s)}"><span class="ico">{ICONS[sv["icon"]]}</span>'
                   f'<{heading_tag}>{E(sv["name"])}</{heading_tag}><p>{E(sv["short"])}</p><span class="more">자세히 보기 →</span></a>')
    return f'<div class="cards">{"".join(out)}</div>'


def region_chips(r, link_fn=None):
    link_fn = link_fn or (lambda d: p_district(r, d))
    return '<ul class="chips">' + "".join(
        f'<li><a href="{link_fn(code)}">{E(name)}</a></li>' for code, name, _ in REGIONS[r]["districts"]) + "</ul>"


# ------------------------------------------------------------------ pages
def build_home():
    vis_types = [("아파트·오피스텔", "지하·지상 주차장 주차선 재도색과 동선 정비"),
                 ("상가·오피스 빌딩", "영업시간을 피한 야간·주말 구역별 작업"),
                 ("공장·물류센터", "지게차·화물차 동선과 보행 통로 구분 표시"),
                 ("공공시설·관광지", "넓은 야외 주차장 구획과 진입 동선 안내")]
    sites = "".join(f'<li><b>{E(a)}</b><span>{E(b)}</span></li>' for a, b in vis_types)
    region_blocks = "".join(
        f'<div class="region"><h3><a href="{p_region(r)}">{E(REGIONS[r]["name"])} 시공 안내</a></h3>{region_chips(r)}</div>'
        for r in REGION_ORDER)
    faq, faq_ld = faq_html(HOME_FAQ)
    body = f'''
<section class="hero">
  <div class="wrap">
    <p class="eyebrow">서울 · 경기 · 인천 · 충남 · 충북</p>
    <h1>주차라인 도색부터<br>주차장 안전시설물 설치까지</h1>
    <p class="lead">주차라인 도색, 카스토퍼·차선규제봉·볼라드 설치를 한 업체에서 진행합니다. 아파트, 상가, 공장, 공공시설 주차장 모두 현장 상태를 확인하고 맞는 방법으로 시공합니다.</p>
    <div class="hero-btns">{call_btn()}{sms_btn()}<a class="btn btn-ghost" href="#services">시공 서비스 보기</a></div>
  </div>
</section>
<section class="sec" id="services"><div class="wrap"><h2>{E(C.BRAND)} 주요 시공 서비스</h2>{service_cards(p_service)}</div></section>
<section class="sec alt"><div class="wrap"><h2>이런 현장을 시공합니다</h2><ul class="sites">{sites}</ul></div></section>
{works_html(title="최근 시공 사례")}
{process_html()}
{price_html()}
<section class="sec alt" id="area"><div class="wrap"><h2>{E(C.BRAND)} 시공 가능 지역</h2><p class="sub">시·군·구를 누르면 지역별 시공 안내를 볼 수 있습니다.</p>{region_blocks}</div></section>
{faq}
{cta_html("주차장 시설물 시공 상담")}
'''
    title = f"{C.BRAND} | 주차라인 도색·카스토퍼·차선규제봉·볼라드 설치"
    desc = f"주차라인 도색·카스토퍼·차선규제봉·볼라드 설치 전문 {C.BRAND}. 서울·경기·인천·충남·충북 시공 상담 {C.PHONE}"
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": C.BRAND, "alternateName": C.BRAND_EN, "url": url("/")}
    layout("/", title, desc, body, [site_ld, faq_ld], "1.0")


def build_service(s):
    sv = SERVICES[s]
    crumb, crumb_ld = breadcrumb([("홈", "/"), (sv["name"], p_service(s))])
    items = "".join(f'<li><b>{E(t)}</b><span>{E(d)}</span></li>' for t, d in sv["items"])
    checks = "".join(f'<li>{E(c)}</li>' for c in sv["checks"])
    short = {"apt": "아파트·오피스텔", "office": "상가·오피스 빌딩", "industrial": "공장·물류센터",
             "oldtown": "빌라·소규모 상가", "newtown": "신축 건물·공공시설", "rural": "관광지·야외 주차장"}
    type_rows = "".join(
        f'<li><b>{E(short[t])}</b><span>{E(TYPE_SERVICE[t][s])}</span></li>'
        for t in ["apt", "office", "industrial", "oldtown", "newtown", "rural"])
    regions = "".join(
        f'<div class="region"><h3><a href="{p_region(r)}">{E(REGIONS[r]["name"])} {E(sv["name"])}</a></h3>'
        f'{region_chips(r, lambda d, r=r: p_ds(r, d, s))}</div>' for r in REGION_ORDER)
    others = "".join(f'<li><a href="{p_service(o)}">{E(SERVICES[o]["name"])}</a></li>' for o in SERVICE_ORDER if o != s)
    faq, faq_ld = faq_html(sv["faq"] + SV[s]["faq_extra"] + DEEP[s]["faq_more"])
    deep = deep_html(s)
    body = f'''
{crumb}
<section class="hero small"><div class="wrap">
  <p class="eyebrow">{E(sv["aka"])}</p>
  <h1>{E(sv["tail"])}</h1>
  <p class="lead">{E(sv["intros"][0].format(loc="서울·경기·인천·충남·충북"))}</p>
  <div class="hero-btns">{call_btn()}{sms_btn()}</div>
</div></section>
<section class="sec"><div class="wrap"><h2>{E(sv["name"])} 작업 범위</h2><ul class="items">{items}</ul></div></section>
{deep}
<section class="sec alt"><div class="wrap"><h2>현장별 시공 포인트</h2><ul class="sites">{type_rows}</ul></div></section>
<section class="sec"><div class="wrap"><h2>시공 전 확인 사항</h2><ul class="checks">{checks}</ul></div></section>
{works_html(service=s, title=sv["name"] + " 시공 사례")}
{process_html()}
{price_html(sv["name"] + " ")}
{faq}
<section class="sec alt"><div class="wrap"><h2>지역별 {E(sv["name"])}</h2>{regions}</div></section>
<section class="sec"><div class="wrap"><h2>함께 많이 하는 작업</h2><ul class="chips">{others}</ul></div></section>
<section class="sec"><div class="wrap">{updated_html()}</div></section>
{cta_html(sv["name"] + " 상담")}
'''
    title = f"{sv['tail']} | {C.BRAND}"
    desc = f"{sv['name']} 전문 {C.BRAND}. 서울·경기·인천·충남·충북 {sv['aka'].split(', ')[1]} 시공 상담 {C.PHONE}"
    layout(p_service(s), title, desc, body,
           [crumb_ld, service_ld(sv["name"], "서울·경기·인천·충남·충북", p_service(s)), faq_ld], "0.9")


def build_region(r):
    rg = REGIONS[r]
    crumb, crumb_ld = breadcrumb([("홈", "/"), (rg["name"] + " 시공 안내", p_region(r))])
    # 유형별로 묶어서 보여주기
    groups = {}
    for code, name, t in rg["districts"]:
        groups.setdefault(t, []).append((code, name))
    group_html = "".join(
        f'<div class="region"><h3>{E(TYPES[t]["label"])}</h3><ul class="chips">'
        + "".join(f'<li><a href="{p_district(r, c)}">{E(n)}</a></li>' for c, n in lst) + "</ul></div>"
        for t, lst in groups.items())
    svc_table = "".join(
        f'<div class="region"><h3><a href="{p_service(s)}">{E(rg["name"])} {E(SERVICES[s]["name"])}</a></h3>'
        f'{region_chips(r, lambda d, s=s: p_ds(r, d, s))}</div>' for s in SERVICE_ORDER)
    topic, rq, ra = REGION_TOPIC[r]
    faq_list = [(rq, ra), (f"{rg['name']} 어느 지역까지 시공하나요?", f"{', '.join(n for _, n, _ in rg['districts'])}입니다.")]
    faq, faq_ld = faq_html(faq_list)
    body = f'''
{crumb}
<section class="hero small"><div class="wrap">
  <p class="eyebrow">{E(topic)}</p>
  <h1>{E(rg["name"])} 주차라인 도색·주차장 시설물 시공</h1>
  <p class="lead">{E(rg["about"])}</p>
  <div class="hero-btns">{call_btn()}{sms_btn()}</div>
</div></section>
<section class="sec"><div class="wrap"><h2>{E(rg["name"])} 시공 서비스</h2>{service_cards(p_service)}</div></section>
<nav class="sec alt" aria-label="시·군·구별 안내"><div class="wrap"><h2>{E(rg["name"])} 시·군·구별 시공 안내</h2>{group_html}</div></nav>
<nav class="sec" aria-label="서비스별 안내"><div class="wrap"><h2>{E(rg["name"])} 서비스별 바로가기</h2>{svc_table}</div></nav>
{faq}
<section class="cta"><div class="wrap"><h2>{E(rg["name"])} 상담</h2><div class="cta-btns">{call_btn("시공 문의", "btn btn-call big")}{sms_btn("문자로 사진 보내기", "btn btn-sms big")}</div></div></section>
'''
    name = NAMES["all"][REGION_ORDER.index(r)]
    title = f"{rg['name']} {name}, {topic} | {C.BRAND}"
    desc = f"{rg['name']} {', '.join(n for _, n, _ in rg['districts'][:4])} 등 {len(rg['districts'])}곳 주차장 시공 상담. {topic} 안내"
    layout(p_region(r), title, desc, body,
           [crumb_ld, service_ld("주차장 시설물 시공", rg["full"], p_region(r)), faq_ld], "0.8")


# ---- 페이지마다 겹치지 않는 주제 배정
#   a      : 같은 서비스의 지역끼리 11개를 나눠 씁니다.
#   b·c·d  : 전체 지역 페이지(지역 × 서비스)가 19개씩을 서로 다른 조합으로 씁니다.
KEYS = ["all"] + SERVICE_ORDER
DISTRICT_ORDER = [(r, d) for r in REGION_ORDER for d, _, _ in REGIONS[r]["districts"]]


def assign(r, d, k):
    n = DISTRICT_ORDER.index((r, d))
    i = n * len(KEYS) + KEYS.index(k)
    q = 19

    def at(x):
        return (i % q + (i // q) % q * x + i // (q * q) * x * x) % q
    own = BY_SERVICE[k]
    return own[(n + n // len(own)) % len(own)], COMMON["b"][at(1)], COMMON["c"][at(2)], COMMON["d"][at(3)]


NAMES = {
    "all": ["주차장 시설물 시공", "주차장 정비", "주차라인·카스토퍼 시공", "주차장 안전시설물", "주차장 도색·시설물"],
    "parking-line": ["주차라인 도색", "주차선 도색", "주차선 재도색", "주차구획선 도색", "주차장 라인 도색"],
    "car-stopper": ["카스토퍼 설치", "카스토퍼 교체", "차량멈춤턱 설치", "주차블럭 설치", "카스토퍼 시공"],
    "traffic-post": ["차선규제봉 설치", "차선규제봉 교체", "탄력봉 설치", "시선유도봉 설치", "주차장 규제봉 시공"],
    "bollard": ["볼라드 설치", "볼라드 교체", "차량진입방지봉 설치", "스테인리스 볼라드 설치", "볼라드 시공"],
}
DUP_NAMES = {"중구", "동구", "서구", "강서구", "광주시"}


def first(text):
    return text.split(". ")[0].rstrip(".") + "."


def build_area(r, d, dname, t, k):
    """시·군·구 대표 페이지(k="all")와 시·군·구 × 서비스 페이지"""
    rg = REGIONS[r]
    s = None if k == "all" else k
    svc = SERVICES[s]["name"] if s else "주차장 시설물 시공"
    path = p_ds(r, d, s) if s else p_district(r, d)
    key = path
    (a1, a2, a3), about = AREAS[(r, d)]
    loc = f"{rg['name']} {dname}"
    label = loc if dname in DUP_NAMES else dname
    m, b, c, e = assign(r, d, k)
    name = pick(key + "name", NAMES[k])

    crumbs = [("홈", "/"), (rg["name"], p_region(r)), (dname, p_district(r, d))]
    if s:
        crumbs.append((svc, path))
    crumb, crumb_ld = breadcrumb(crumbs)

    title = pick(key + "title", [
        f"{label} {name}, {m[0]} | {C.BRAND}",
        f"{label} {name} - {m[0]}·{b[0]}",
        f"{m[0]} | {label} {name}",
        f"{label} {a1} {name}: {b[0]}",
        f"{label} {name}, {b[0]} | {C.BRAND}",
    ])
    desc = pick(key + "desc", [
        f"{loc} {a1}·{a2} {svc} 상담. {first(m[1])}",
        f"{first(m[1])} {loc} {svc} 안내.",
        f"{loc} {svc}: {m[0]}, {b[0]}. {a1}·{a2}·{a3} 출장 상담.",
        f"{a1}에서 {a3}까지 {dname} {svc}. {first(b[1])}",
    ])
    if len(desc) > 80:
        desc = f"{loc} {svc}: {m[0]}, {b[0]}. {a1}·{a2}·{a3} 출장 상담."

    lead = pick(key + "lead", [
        f"{a1}, {a2}, {a3}에서 {josa(svc, '을를')} 알아보신다면 ‘{m[0]}’부터 읽어 보세요.",
        f"{loc} 주차장을 손보기 전에 알아 둘 ‘{m[0]}’, 그리고 ‘{b[0]}’ 이야기입니다.",
        f"{dname} {a2} 주차장 사진을 보내 주시면 {svc} 방법을 살펴봅니다. 먼저 ‘{m[0]}’ 내용을 확인하세요.",
        f"‘{b[0]}’ 준비가 되어 있으면 {dname} 공사가 한결 수월합니다. {josa(a1, '과와')} {a3}도 상담합니다.",
        f"{a1}부터 {a3}까지 {dname} {svc} 문의를 받습니다. 이번 글은 ‘{m[0]}’입니다.",
        f"{a2} 건물을 관리하신다면 ‘{b[0]}’도 놓치지 마세요. {dname} {svc} 안내를 정리했습니다.",
    ])

    site = pick(key + "site", TYPES[t]["sites"])
    lot = site if site.endswith("주차장") else site + " 주차장"
    local = pick(key + "local", [
        f"이 가운데 {a1} {lot}이라면 차가 드나드는 시간과 비울 수 있는 칸을 알려 주세요.",
        f"{a2}나 {a3}처럼 동네마다 건물이 달라 {site}인지 먼저 여쭙니다.".replace(f"{a2}나", josa(a2, ("이나", "나"))),
        f"{lot}은 {a3} 쪽에서 들어오는 길과 공사 차를 세울 자리도 함께 봅니다.",
        f"{a1}과 {a2} 어느 쪽이든 {site} 관리자분과 날짜부터 맞춥니다.".replace(f"{a1}과", josa(a1, "과와")),
        f"{dname} {site} 현장은 바닥 사진과 이용 안내문을 같이 보내 주시면 일정을 짜기 좋습니다.",
    ])
    lf = pick(key + "lf", [
        (f"{a1}에도 출장 오나요?", f"네, {a1}뿐 아니라 {a2}, {a3}도 {dname} 출장 범위입니다."),
        (f"{a2} 현장은 무엇을 알려 드리면 되나요?", f"{a2} 건물 종류와 칸 수, 원하는 날짜입니다. {dname} 어느 쪽 입구인지도 적어 주세요."),
        (f"{a3} 일정은 어떻게 잡나요?", f"{a1}, {a2} 쪽 일정과 {a3}까지 이동 시간을 보고 정합니다."),
        (f"{dname} 소규모 주차장도 되나요?", f"됩니다. {a2} 빌라나 {a3} 상가처럼 칸이 적은 곳은 손볼 곳을 한꺼번에 적어 주세요."),
        (f"{a1}과 {a3} 두 곳을 같이 맡길 수 있나요?".replace(f"{a1}과", josa(a1, "과와")), f"주소별 사진을 나눠 주시면 {dname} 안에서 이어 할 수 있는지 봅니다."),
    ])
    faq, faq_ld = faq_html([c, e, lf], f"{dname} 질문과 답")

    summ = [("출장 지역", f"{loc} {a1}·{a2}·{a3} 외"), ("주제", f"{m[0]}, {b[0]}"), ("질문", f"{c[0]} / {e[0]}")]
    summ_html = "".join(f"<li><b>{E(x)}</b><span>{E(y)}</span></li>" for x, y in summ)
    topics = "".join(f'<h2{" class=mt" if n else ""}>{E(x)}</h2><p class="para">{E(y)}</p>' for n, (x, y) in enumerate([m, b]))
    h_local = pick(key + "hl", [f"{dname} 현장 특징", f"{a1}·{a2} 주차장 환경", f"{a3}까지 {dname} 살펴보기", f"{loc} 방문 참고"])

    # 사진은 실제 작업 종류만 설명합니다 (특정 지역 사진이 아닙니다)
    photos = [w for w in C.WORKS if w.get("region") == r and w.get("district") == d and (not s or w.get("service") == s)]
    if not photos:
        photos = [w for w in C.WORKS if w.get("service") == (s or SERVICE_ORDER[DISTRICT_ORDER.index((r, d)) % 4])][:1]
    photo_html = "".join(
        f'<figure class="work"><img src="/images/works/{E(w["file"])}" alt="{E(w["alt"])}" loading="lazy" width="600" height="450"></figure>'
        for w in photos)

    svc_links = "".join(f'<li><a href="{p_ds(r, d, o)}">{E(dname)} {E(SERVICES[o]["name"])}</a></li>' for o in SERVICE_ORDER if o != s)
    lst = [(cc, n) for cc, n, _ in rg["districts"]]
    at = [cc for cc, _ in lst].index(d)
    near = [lst[(at + n + 1) % len(lst)] for n in range(min(8, len(lst) - 1))]
    near_html = "".join(f'<li><a href="{p_ds(r, cc, s) if s else p_district(r, cc)}">{E(n)}</a></li>' for cc, n in near)
    more = (f'<a href="{p_service(s)}">{E(svc)} 작업 방법·비용 기준 보기 →</a>' if s
            else '<a href="/guide/parking-space-size">주차구획 크기 기준 보기 →</a>')
    body = f"""
{crumb}
<section class="hero small"><div class="wrap">
  <p class="eyebrow">{E(m[0])}</p>
  <h1>{E(loc)} {E(svc)}</h1>
  <p class="lead">{E(lead)}</p>
  <div class="hero-btns">{call_btn()}{sms_btn()}</div>
</div></section>
<section class="sec alt"><div class="wrap"><h2>{E(dname)} 한눈에 보기</h2><ul class="factors">{summ_html}</ul></div></section>
<section class="sec"><div class="wrap">{topics}<p class="para mt">{more}</p></div></section>
<section class="sec alt"><div class="wrap"><h2>{E(h_local)}</h2>
<p class="para">{E(josa(dname, "은는"))} {E(about)}</p><p class="para">{E(local)}</p>
<div class="works mt">{photo_html}</div></div></section>
{faq}
<nav class="sec alt" aria-label="관련 페이지"><div class="wrap"><h2>{E(dname)} 시공 안내</h2><ul class="chips">{svc_links}</ul>
<h2 class="mt">{E(rg["name"])} 다른 지역</h2><ul class="chips">{near_html}<li><a href="{p_region(r)}">{E(rg["name"])} 전체</a></li></ul></div></nav>
<section class="cta"><div class="wrap"><h2>{E(dname)} 상담</h2><div class="cta-btns">{call_btn("시공 문의", "btn btn-call big")}{sms_btn("문자로 사진 보내기", "btn btn-sms big")}</div></div></section>
"""
    layout(path, title, desc, body,
           [crumb_ld, service_ld(svc, f"{rg['full']} {dname}", path), faq_ld], "0.6" if s else "0.7")


def build_privacy():
    crumb, crumb_ld = breadcrumb([("홈", "/"), ("개인정보처리방침", "/privacy")])
    who = C.BRAND + (f"(대표 {C.CEO})" if C.CEO else "")
    contact = C.PHONE + (f", {C.EMAIL}" if C.EMAIL else "")
    body = f'''
{crumb}
<section class="sec"><div class="wrap prose">
<h1>개인정보처리방침</h1>
<p>{E(who)}(이하 "회사")는 이용자의 개인정보를 중요하게 생각하며 「개인정보 보호법」을 지킵니다.</p>
<h2>1. 수집하는 개인정보</h2>
<p>이 홈페이지는 회원가입이나 온라인 문의 양식을 운영하지 않으며, 홈페이지를 통해 개인정보를 직접 수집하지 않습니다. 전화·문자·메신저로 상담하실 때 이름, 연락처, 현장 주소, 현장 사진을 받을 수 있습니다.</p>
<h2>2. 이용 목적</h2>
<p>받은 정보는 상담, 견적 안내, 현장 방문과 시공 진행에만 사용합니다.</p>
<h2>3. 보관 기간</h2>
<p>상담·시공이 끝나면 지체 없이 파기합니다. 다만 관련 법령에 따라 보관해야 하는 거래 기록은 정해진 기간 동안 보관합니다.</p>
<h2>4. 제3자 제공</h2>
<p>이용자의 동의나 법령에 근거가 있는 경우를 제외하고 개인정보를 다른 곳에 제공하지 않습니다.</p>
<h2>5. 문의</h2>
<p>개인정보 관련 문의: {E(contact)}</p>
<p>시행일: {TODAY}</p>
</div></section>'''
    layout("/privacy", f"개인정보처리방침 | {C.BRAND}", f"{C.BRAND} 개인정보처리방침", body, [crumb_ld], "0.2")


def build_404():
    body = f"""<section class="hero small"><div class="wrap"><h1>페이지를 찾을 수 없습니다</h1>
<p class="lead">주소가 바뀌었거나 없는 페이지입니다. 아래에서 원하는 서비스를 찾아보세요.</p>
<div class="hero-btns"><a class="btn btn-ghost" href="/">홈으로</a>{call_btn()}</div></div></section>
<section class="sec"><div class="wrap">{service_cards(p_service)}</div></section>"""
    DATA["notFound"] = body


# ------------------------------------------------------------------ assets
SRC_IMAGES = {  # 기존 저장소 사진 → 최적화한 새 이름
    "B3F40103-F8FC-48AA-9110-5BEE366D5031.png": "works/parking-line-before-after.webp",
    "19B5F346-C059-467C-8C8C-A28AC5022ADA.png": "works/car-stopper-before-after.webp",
    "2ECD662C-1E98-469A-986F-D122566EDBD0.png": "works/traffic-post-before-after.webp",
    "CB826D31-99D4-4720-AB49-26A9C7F83B26.png": "works/bollard-before-after.webp",
}


def write_assets():
    from PIL import Image
    img_dir = os.path.join(PUBLIC, "images")
    os.makedirs(os.path.join(img_dir, "works"), exist_ok=True)
    for src, dst in SRC_IMAGES.items():
        sp = os.path.join(PUBLIC, src)
        dp = os.path.join(img_dir, dst)
        if os.path.exists(sp) and not os.path.exists(dp):
            im = Image.open(sp).convert("RGB")
            im.thumbnail((1200, 1200))
            im.save(dp, "WEBP", quality=80, method=6)
    logo_src = os.path.join(PUBLIC, "4B52D3F3-7C49-442C-AFAB-43E3127E5C0E.png")
    if os.path.exists(logo_src):
        for size, name in ((96, "images/logo.png"), (192, "icon.png"), (180, "apple-icon.png")):
            dp = os.path.join(PUBLIC, name)
            if not os.path.exists(dp):
                im = Image.open(logo_src).convert("RGB")
                im.thumbnail((size, size))
                im.save(dp, optimize=True)
    og = os.path.join(PUBLIC, "og.png")
    if not os.path.exists(og):
        make_og(og)
    shutil.copy(os.path.join(ROOT, "style.css"), os.path.join(REPO, "app", "globals.css"))


def make_og(path):
    from PIL import Image, ImageDraw, ImageFont
    fp = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    def font(sz):
        return ImageFont.truetype(fp, sz, index=1) if os.path.exists(fp) else ImageFont.load_default()
    im = Image.new("RGB", (1200, 630), "#111111")
    dr = ImageDraw.Draw(im)
    for i in range(-2, 14):
        x = i * 110
        dr.polygon([(x, 630), (x + 50, 630), (x + 130, 540), (x + 80, 540)], fill="#FFC400")
    dr.rectangle([0, 0, 1200, 8], fill="#FFC400")
    dr.text((80, 90), C.BRAND, font=font(120), fill="#FFC400")
    dr.text((80, 250), "주차라인 도색 · 카스토퍼 · 차선규제봉 · 볼라드", font=font(46), fill="#FFFFFF")
    dr.text((80, 320), "서울 · 경기 · 인천 · 충남 · 충북", font=font(40), fill="#BBBBBB")
    dr.text((80, 410), "시공 상담 " + C.PHONE, font=font(52), fill="#FFFFFF")
    im.save(path, optimize=True)


def write_rss():
    now = datetime.datetime.now(datetime.timezone.utc)
    items = "".join(f"<item><title>{E(t)}</title><link>{url(p)}</link><pubDate>{now:%a, %d %b %Y %H:%M:%S} +0000</pubDate></item>"
                    for p, pr, t in PAGES)
    with open(os.path.join(PUBLIC, "rss.xml"), "w", encoding="utf-8") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{E(C.BRAND)}</title>'
                f'<link>{url("/")}</link><description>주차라인 도색·주차장 시설물 시공</description>{items}</channel></rss>\n')


def write_llms():
    """AI 검색이 사이트를 이해하기 쉽게 정리한 요약 파일 (/llms.txt)"""
    out = [f"# {C.BRAND} ({C.BRAND_EN})", "",
           "> 서울·경기·인천·충남·충북 주차장 시공 업체. 주차라인 도색, 카스토퍼·차선규제봉·볼라드 설치와 교체를 합니다.", "",
           f"- 전화·문자: {C.PHONE} (상담 {C.HOURS})", "- 견적 방법: 주차장 전체, 바닥, 기존 시설물 사진 3장을 문자로 전송", "", "## 서비스"]
    out += [f"- [{SERVICES[s]['name']}]({url(p_service(s))}): {SERVICES[s]['short']}" for s in SERVICE_ORDER]
    out += ["", "## 기준 자료"] + [f"- [{g['h1']}]({url('/guide/' + k)}): {g['desc']}" for k, g in GUIDES.items()]
    out += ["", "## 견적이 달라지는 요인"] + [f"- {a}: {b}" for a, b in PRICE_FACTORS]
    out += ["", "## 자주 묻는 질문"] + [f"- {q} {a}" for s in SERVICE_ORDER for q, a in SERVICES[s]["faq"]]
    out += ["", "## 시공 지역"] + [f"- [{REGIONS[r]['name']}]({url(p_region(r))}): {', '.join(n for _, n, _ in REGIONS[r]['districts'])}" for r in REGION_ORDER]
    with open(os.path.join(PUBLIC, "llms.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


# ------------------------------------------------------------------ main
def main():
    write_assets()
    build_home()
    for s in SERVICE_ORDER:
        build_service(s)
    for r in REGION_ORDER:
        build_region(r)
    for r in REGION_ORDER:
        for d, dname, t in REGIONS[r]["districts"]:
            for k in KEYS:
                build_area(r, d, dname, t, k)
    for g in GUIDES:
        build_guide(g)
    build_privacy()
    build_404()
    header, footer, floatc = chrome()
    DATA.update(site=C.SITE_URL, brand=C.BRAND, header=header, footer=footer, floatCall=floatc,
                business=business_ld(), naver=C.NAVER_VERIFICATION, lastmod=TODAY)
    os.makedirs(os.path.join(REPO, "data"), exist_ok=True)
    with open(os.path.join(REPO, "data", "site.json"), "w", encoding="utf-8") as f:
        json.dump(DATA, f, ensure_ascii=False, separators=(",", ":"))
    write_rss()
    write_llms()
    print(f"완료: {len(PAGES)}개 페이지 → data/site.json")


if __name__ == "__main__":
    main()
