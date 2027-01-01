"""Check rendered HTML independent of the generator's link registry."""
from html.parser import HTMLParser
import json
from datetime import datetime, timezone
from page_dates import stamp
from xml.etree import ElementTree as ET
from publish_site import OUT, BASE, substantive
from gnal import check


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.canonical = []
        self.description = ''
        self.noindex = False
        self.headers = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href', '').startswith(BASE):
            self.links.add(a['href'].split('#', 1)[0])
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonical.append(a['href'])
        if tag == 'meta' and a.get('name') == 'description':
            self.description = a['content']
        if tag == 'meta' and a.get('name') == 'robots':
            self.noindex = 'noindex' in a['content']
        if tag == 'h1':
            self.headers += 1


def verify():
    import check_faq
    check_faq.verify()
    home = (OUT/'index.html').read_text(encoding='utf8')
    for asset in ('images/dawson-illustration.webp', 'images/hot-cell-2015.webp'):
        check(asset in home and (OUT/asset).is_file(), 'Missing archive image ' + asset)
    for template in ('contribute.yml', 'correction.yml'):
        check('/issues/new?template=' + template in home, 'Missing form link ' + template)
    claim = dict(kind='claim', id='sample', status='tentative')
    check(not substantive(claim), 'Unclassified tentative claim')
    check(substantive(dict(claim, publication='article')), 'Article omitted')
    check(not substantive(dict(claim, publication='journal', status='confirmed')), 'Journal indexed')
    check(not substantive(dict(claim, publication='article', replacedBy='new')), 'Old revision indexed')
    urls = ET.parse(OUT / 'sitemap.xml').findall('{*}url/{*}loc')
    listed = {x.text for x in urls}
    check(len(listed) == len(urls) <= 50000 and BASE in listed, 'Invalid sitemap')
    faq_files = list((OUT/'faq').glob('*/index.html'))
    check(faq_files and BASE+'faq/' in listed and BASE+'faq/' in home, 'Missing FAQ')
    directory = (OUT/'faq/index.html').read_text(encoding='utf8')
    for f in faq_files:
        url = BASE+'faq/'+f.parent.name+'/'
        doc = f.read_text(encoding='utf8')
        for name in ('answer', 'technical'):
            part = doc.split(f'<p class="{name}">', 1)[-1].split('</p>',1)[0]
            check(part in directory and '<span class="refs"><a href="http' in part, url)
            if name == 'answer':
                check(part.startswith(('<strong>Yes.</strong>', '<strong>No.</strong>')), url)
        check(url in listed and 'class="answer"' in doc and BASE+'timeline/' in doc
              and 'Source record' in doc and ' ↗</a>' in doc, 'Incomplete FAQ '+url)
    history = json.loads((OUT/'page-dates.json').read_text(encoding='utf8'))
    for node in ET.parse(OUT/'sitemap.xml').findall('{*}url'):
        key = node.findtext('{*}loc').removeprefix(BASE)
        check(node.findtext('{*}lastmod') == history[key]['updated'], 'Wrong lastmod '+key)
    sample = '<h1>Example</h1>'
    _, old = stamp(sample, None, datetime(2026,1,1,tzinfo=timezone.utc))
    later = datetime(2026,1,2,tzinfo=timezone.utc)
    check(stamp(sample, old, later)[1] == old, 'Unchanged page date moved')
    check(stamp(sample+'new', old, later)[1]['updated'] != old['updated'], 'Stale timestamp')
    seen, pending, eligible = set(), [BASE], set()
    while pending:
        url = pending.pop()
        if url in seen:
            continue
        seen.add(url)
        rel = url.removeprefix(BASE)
        parser = Audit()
        doc = (OUT / rel / 'index.html').read_text(encoding='utf8')
        when = history[rel]['updated']
        check(datetime.fromisoformat(when).tzinfo and doc.count('class="page-updated"') == 1
              and f'Last updated <time datetime="{when}">' in doc, 'Missing timestamp '+url)
        parser.feed(doc)
        parser.close()
        check(parser.canonical == [url] and parser.description and parser.headers == 1, url)
        if not parser.noindex:
            check(not rel.startswith('journal/'), url)
            eligible.add(url)
        pending.extend(parser.links - seen)
    check(eligible == listed, 'Sitemap disagrees with robots metadata')
    check(len(seen) == len(list(OUT.rglob('*.html'))), 'Orphan HTML')
    print(f'Validated {len(seen)} reachable pages and {len(listed)} canonical sitemap URLs')


if __name__ == '__main__':
    verify()
