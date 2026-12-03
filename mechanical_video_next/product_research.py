"""Bounded discovery for the existing Producer research handoff."""

import argparse
import json
from pathlib import Path
import re
from urllib.error import URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from .reference_library import canonical_video_id, product_implementations
from .source_policy import FIELD, NO_PATENT_POLICY_VERSION, check_identity, validate_sources
from . import joint_timeline as joint
from scripts.common import ROOT, digest

VERSION = 1
MAX_RESPONSE = 1024 * 1024
SEARCH_FILLER = {'why', 'how', 'what', 'the', 'with', 'and', 'does', 'can', 'for', 'from',
                 'after', 'before', 'that', 'when'}
RESEARCH_QUESTIONS = {
    'use': '用户操作时能看到什么反差，外观或操作提供什么参照？',
    'construction': '哪处导向、支撑、限位、紧固、密封或材料影响结果？',
    'motion': '沿力、运动、能量、材料或信号追到结果，哪一环引出下一问？',
    'tradeoff': '资料支持哪种设计差异、使用收益或适用条件？',
    'experiment': '保留共同条件，撤掉一个部件或改变一个量，会出现什么可观察差别？',
    'failure': '实际故障和正常状态在哪里分岔？有什么能排除相似症状？',
    'science': '材料、摩擦、热、压力、流体、电气或控制，哪个实际约束解释了结构为何存在？',
}


def topic_handoff(topic, sources):
    """Carry public leads forward for model and movement inspection."""
    leads = []
    for source_id in topic['sources']:
        source = sources[source_id]
        url = source['location']
        if urlsplit(url).scheme not in {'http', 'https'}:
            continue
        leads.append(dict(url=url, title=source['title'], status='UNKNOWN',
                          license='REFERENCE_ONLY'))
    return dict(topic_id=topic['id'], product=topic['name'], question=topic['question'],
                evidence_to_check=topic.get('technical_evidence', 'UNKNOWN'), leads=leads,
                production_basis=production_basis(topic))


def production_basis(topic):
    """Surface reusable records and the creative evidence needed before committing to a model."""
    asset_paths = sorted((ROOT / 'productions').glob('*/*.asset.json'))
    records = []
    for path in asset_paths:
        record = json.loads(path.read_text())
        if record.get('topic_id') == topic['id']:
            records.append({key: record[key] for key in ('model', 'scope')} |
                           {'record': str(path.relative_to(ROOT))})
    return {
        'registered_assets': records,
        'asset_search_order': ['project assets', 'manufacturer CAD and spare parts',
                               'manufacturer photos, video and service manuals', 'observed teardown',
                               'licensed third-party models', 'standard components',
                               'hybrid reconstruction', 'reference-driven reconstruction'],
        'visual_discoveries': topic.get('depth', []),
        'research_questions': RESEARCH_QUESTIONS,
        'develop': ['follow an observable operation through verified contacts to its working result',
                    'record which change the viewer can see and which additional view the explanation needs',
                    'identify the product, workpiece and parts needed for a demonstration while selecting discoveries',
                    'check actual model evidence, source rights and observable limits of any teaching comparison'],
        'duration_guidance_seconds': {'regular': [60, 180], 'deep': [120, 300]},
        'short_format': 'Single visible finding, explicit short request or supported experiment',
    }


def discoveries(rows, *, root):
    """Index selected findings backed by located, locally bound observations."""
    if not isinstance(rows, list):
        raise ValueError('Selected research discoveries must be a list')
    indexed = {}
    for row in rows:
        if not isinstance(row, dict) or any(
                not isinstance(row.get(key), str) or not row[key].strip()
                for key in ('id', 'discovery', 'relevance', 'limitations')):
            raise ValueError('A discovery needs an ID, finding, relevance and scope')
        if row['id'] in indexed:
            raise ValueError(f"Duplicate discovery {row['id']}")
        evidence = row.get('evidence')
        if not isinstance(evidence, list) or not evidence:
            raise ValueError('A discovery needs located research evidence')
        for item in evidence:
            if not isinstance(item, dict) or any(not isinstance(item.get(key), str) or not item[key].strip()
                                                 for key in ('source', 'position', 'path', 'sha256')):
                raise ValueError('Bind the actual observation, public source and position')
            path = joint.bound(item, root=root)
            validate_sources({'evidence': dict(item, path=str(path.resolve()))},
                             policy={FIELD: NO_PATENT_POLICY_VERSION})
        indexed[row['id']] = row
    return indexed


def search(query):
    if query['category'] == 'ifixit':
        url = 'https://www.ifixit.com/api/2.0/search/' + quote(query['query'], safe='') + '?limit=6'
    else:
        url = 'https://www.bing.com/search?' + urlencode(
            {'format': 'rss', 'q': query['query'], 'setlang': query['language']})
    with urlopen(Request(url, headers={'User-Agent': 'MechanicalVideoNext/1.0'}), timeout=5) as response:
        body = response.read(MAX_RESPONSE + 1)
    if len(body) > MAX_RESPONSE:
        raise ValueError('Search response exceeds the byte budget')
    if query['category'] == 'ifixit':
        return [(row['url'], row.get('title', '')) for row in json.loads(body)['results'] if row.get('url')]
    root = ElementTree.fromstring(body)
    if root.tag != 'rss':
        raise ValueError('Search provider did not return RSS')
    return [(row.findtext('link'), row.findtext('title')) for row in root.findall('./channel/item')]


def matches_inquiry(query, result):
    """Filter obvious search noise while allowing subject-independent science sources."""
    def terms(value):
        words = set(re.findall(r'[a-z0-9][a-z0-9-]{2,}', value.casefold())) - SEARCH_FILLER
        for phrase in re.findall(r'[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+', value):
            words.update(phrase[index:index + 2] for index in range(len(phrase) - 1))
        return words

    requested = terms(query)
    return bool(requested) and len(requested & terms(result)) >= min(2, len(requested))


def discover(plan, *, lookup=search):
    """Keep all search hits as leads until a located inspection is registered."""
    pinned = plan['model'] if plan['model_locked'] else None
    implementations = product_implementations(plan['cached'], pinned_model=pinned)
    leads, attempts = {}, []
    seen = {row['canonical_id'] for row in plan['cached']}
    limit = plan['budget']['distinct_sources']
    product_terms = set(re.findall(r'[a-z0-9][a-z0-9-]{2,}', plan['product'].casefold()))

    def relevant(url, title, query):
        if query['category'] == 'ifixit':
            return True
        text = (title + ' ' + url).casefold()
        if query['category'] in {'audience_question', 'knowledge'}:
            return matches_inquiry(query['query'], text)
        if plan['product'].casefold() in text or (plan['model'] and plan['model'].casefold() in text):
            return True
        # Feeds occasionally substitute unrelated results. Preserve results in
        # other scripts for human inspection when the product has no Latin terms.
        return not product_terms or any(term in text for term in product_terms)

    def add(url, title, category):
        if not url or urlsplit(url).scheme not in {'http', 'https'}:
            return False
        try:
            check_identity(url)
            check_identity(title)
            key = canonical_video_id(url)
        except ValueError:
            return False
        if key in seen or key in leads or len(leads) >= limit:
            return False
        leads[key] = dict(url=url, title=title, category=category,
                          status='UNKNOWN', license='REFERENCE_ONLY')
        return True

    for url in plan['seeds']:
        add(url, '', 'user_reference')
    complete = any(not candidate['missing'] for candidate in implementations)
    queries = [query for query in plan['queries'][:plan['budget']['total_queries']]
               if not complete or query['category'] in {'audience_question', 'knowledge'}]
    if queries:
        attempted = set()
        for query in queries:
            key = query['category'], query['language'], query['query']
            if key in attempted:
                continue
            attempted.add(key)
            try:
                results = lookup(query)
            except (OSError, URLError, ValueError, KeyError, ElementTree.ParseError) as error:
                attempts.append(dict(query, status='UNKNOWN', error=str(error)))
                continue
            attempts.append(dict(query, status='SEARCHED', results=len(results)))
            # Reserve space for alternate models and asset categories.
            added = 0
            for url, title in results:
                if url and relevant(url, title or '', query) and add(url, title, query['category']):
                    added += 1
                    if added == 2:
                        break
    return dict(version=VERSION, plan_sha256=digest(plan), product=plan['product'],
                question=plan['question'], attempts=attempts, leads=list(leads.values()),
                implementations=implementations,
                status='CACHED_EVIDENCE' if complete else 'INSPECTION_REQUIRED')


def discover_task(task):
    """Run once per plan in the existing task directory."""
    from .workflow import load, lock, write

    task = Path(task)
    data = load(task)
    path = task / data['product_search_plan']
    with lock(task / 'research/.product-discovery.lock', wait=True):
        plan = json.loads(path.read_text())
        output = path.with_name('product-discovery.json')
        if output.is_file() and json.loads(output.read_text()).get('plan_sha256') == digest(plan):
            return output
        write(output, discover(plan))
        return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', type=Path)
    print(discover_task(parser.parse_args().task))
