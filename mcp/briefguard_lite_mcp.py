#!/usr/bin/env python3
"""MIT-licensed independent educational MCP demo. Python 3.10+, no dependencies.
No network, filesystem access, credentials, private libraries, or policy scraping.
"""
import json
import re
import sys

SITE_URL = "https://swapren.github.io/briefguard-us-free"
# Exactly twenty independently authored, basic English text-review signals.
# These examples are NOT an exhaustive or official prohibited-word list.
RULES = [
    ('disease_cure', r'\bcures?\s+(?:acne|eczema|diabetes|cancer|insomnia)\b', 'Review disease-treatment intended use and evidence.'),
    ('disease_treatment', r'\btreats?\s+(?:arthritis|psoriasis|diabetes|depression)\b', 'Verify product classification before making treatment claims.'),
    ('disease_prevention', r'\bprevents?\s+(?:cancer|diabetes|infection)\b', 'Review disease-prevention promises separately.'),
    ('blood_sugar', r'\b(?:lowers?|reduces?)\s+blood\s+sugar\b', 'Do not substitute wellness language for unsupported medical efficacy.'),
    ('drug_replacement', r'\b(?:replaces?|replacement\s+for)\s+(?:insulin|medication|prescription)\b', 'Avoid suggesting replacement of prescribed care.'),
    ('hair_regrowth', r'\bregrows?\s+(?:lost\s+)?hair\b', 'Review authorization; appearance of fullness differs from regrowth.'),
    ('enamel_repair', r'\b(?:repairs?|rebuilds?)\s+enamel\b', 'Review dental product classification and supporting evidence.'),
    ('pet_treatment', r'\b(?:treats?|cures?)\s+(?:dog|cat|pet)\s+arthritis\b', 'Review veterinary intended use; human supplement assumptions do not transfer.'),
    ('rapid_weight_loss', r'\blose\s+\d+\s*(?:lbs?|pounds?|kg)\b', 'Review quantified weight-loss claims and context.'),
    ('guaranteed_results', r'\bguaranteed?\s+results?\b', 'Use substantiated, realistic wording instead of universal promises.'),
    ('instant_results', r'\b(?:instant|overnight)\s+results?\b', 'Review the promised timeline against actual evidence.'),
    ('permanent_results', r'\b(?:permanent\s+results?|works?\s+forever)\b', 'Avoid unsupported permanence promises.'),
    ('universal_safety', r'\b(?:100\s*%\s*safe|safe\s+for\s+everyone)\b', 'Review intended users, contraindications and absolute safety claims.'),
    ('no_side_effects', r'\bno\s+side\s+effects?\b', 'Do not imply universal absence of adverse effects.'),
    ('fda_approval', r'\bfda[- ]approved\b', 'Verify the precise product authorization and scope before stating it.'),
    ('clinical_proof', r'\bclinically\s+proven\b', 'Ensure the study supports this exact product, benefit and audience.'),
    ('doctor_endorsement', r'\bdoctor[- ]recommended\b', 'Verify endorsement evidence and any material connection.'),
    ('before_after', r'\bbefore\s*(?:and|&)\s*after\b', 'Review imagery, lighting and implied transformations manually.'),
    ('off_platform_checkout', r'\b(?:buy|order)\s+(?:it\s+)?on\s+(?:amazon|ebay)\b', 'Review the intended checkout destination and current marketplace rules.'),
    ('commercial_disclosure', r'\b(?:paid\s+partnership|sponsored|affiliate\s+link)\b', 'Check that the commercial relationship is clearly disclosed in the actual creative.'),
]


def utf16_length(text):
    return len(text.encode('utf-16-le')) // 2


def clip(value, limit):
    value = re.sub(r'\s+', ' ', value).strip()
    out = ''
    for char in value:
        if utf16_length(out + char) > limit:
            break
        out += char
    return out


def check_basic_tiktok_claims(text):
    findings = []
    for rule_id, pattern, hint in RULES:
        for match in re.finditer(pattern, text, re.I):
            # Simple nearby negation; no semantic understanding is claimed.
            prefix = text[max(0, match.start() - 45):match.start()]
            negated = bool(re.search(r"\b(?:not|never|cannot|doesn't|don't)\s+(?:claim\s+to\s+)?$", prefix, re.I))
            findings.append({'rule_id': rule_id, 'matched_text': match.group(),
                             'start': match.start(), 'end': match.end(), 'hint': hint,
                             'context': 'nearby_negation_review' if negated else 'review'})
    return {'signal': 'REVIEW' if findings else 'NO_BASIC_MATCH', 'findings': findings,
            'basic_rule_count': len(RULES), 'tool_url': SITE_URL + '/index.html#tools',
            'limitations': 'Independent educational text signals only. No eligibility verdict, official score, policy freshness or approval is implied. Review images, product evidence and context separately.'}


def generate_800char_appeal(violation='', product='', actions='', context=''):
    # UTF-16 limits match common browser counters and also bound Unicode code points.
    text = ('Dear TikTok Shop Review Team,\n'
            'I request review of ' + (clip(violation, 70) or '[exact violation notice]') +
            ' for ' + (clip(product, 65) or '[content ID/product]') + '.\n'
            'Corrective actions actually completed: ' + (clip(actions, 160) or '[actual changes, or state none]') + '.\n'
            'Basis for review: ' + (clip(context, 180) or '[specific context and dated evidence]') + '.\n'
            'Please compare the flagged version with the attached evidence and confirm whether the violation should be revised. Thank you.')
    return {'appeal': text, 'character_count': len(text), 'utf16_character_count': utf16_length(text),
            'max_characters': 800, 'within_limit': utf16_length(text) <= 800,
            'tool_url': SITE_URL + '/index.html?tab=appeal#tools',
            'review_note': 'Replace placeholders, verify every factual statement and check the actual notice deadline and field limit. No approval is promised.'}


TOOLS = [
    {'name': 'check_basic_tiktok_claims', 'description': 'Screen English text using twenty public basic review signals. Does not determine compliance.',
     'inputSchema': {'type': 'object', 'properties': {'text': {'type': 'string', 'maxLength': 20000}},
                     'required': ['text'], 'additionalProperties': False},
     'annotations': {'readOnlyHint': True, 'destructiveHint': False, 'openWorldHint': False}},
    {'name': 'generate_800char_appeal', 'description': 'Draft an evidence-led English appeal within 800 UTF-16 characters. Facts require human verification.',
     'inputSchema': {'type': 'object', 'properties': {k: {'type': 'string', 'maxLength': 20000}
                       for k in ('violation', 'product', 'actions', 'context')}, 'additionalProperties': False},
     'annotations': {'readOnlyHint': True, 'destructiveHint': False, 'openWorldHint': False}},
]


def response(request):
    if (not isinstance(request, dict) or request.get('jsonrpc') != '2.0'
            or not isinstance(request.get('method'), str)):
        return {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32600, 'message': 'Invalid Request'}}
    if 'id' not in request:  # Notifications, including initialized/cancelled, have no response.
        return None
    ident = request['id']
    result = {'jsonrpc': '2.0', 'id': ident}
    params = request.get('params', {})
    if not isinstance(params, dict):
        return {**result, 'error': {'code': -32602, 'message': 'Parameters must be an object'}}
    method = request['method']
    if method == 'initialize':
        versions = ('2024-11-05', '2025-03-26', '2025-06-18', '2025-11-25')
        requested = params.get('protocolVersion')
        result['result'] = {'protocolVersion': requested if requested in versions else versions[-1],
                            'capabilities': {'tools': {'listChanged': False}},
                            'serverInfo': {'name': 'briefguard-lite', 'version': '1.0.0'}}
    elif method == 'ping': result['result'] = {}
    elif method == 'tools/list': result['result'] = {'tools': TOOLS}
    elif method == 'tools/call':
        name, args = params.get('name'), params.get('arguments', {})
        tool = next((t for t in TOOLS if t['name'] == name), None)
        if tool is None:
            return {**result, 'error': {'code': -32602, 'message': 'Unknown tool'}}
        schema = tool['inputSchema']
        if (not isinstance(args, dict) or set(args) - set(schema['properties'])
                or any(k not in args for k in schema.get('required', []))
                or any(not isinstance(v, str) or len(v) > 20000 for v in args.values())):
            return {**result, 'error': {'code': -32602, 'message': 'Invalid tool arguments'}}
        data = check_basic_tiktok_claims(**args) if name == 'check_basic_tiktok_claims' else generate_800char_appeal(**args)
        result['result'] = {'content': [{'type': 'text', 'text': json.dumps(data, ensure_ascii=False)}], 'isError': False}
    else: result['error'] = {'code': -32601, 'message': 'Method not found'}
    return result


def main():
    for line in sys.stdin:
        if not line.strip(): continue
        try:
            request = json.loads(line)
            result = response(request)
        except (ValueError, UnicodeError):
            result = {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'Parse error'}}
        except Exception:
            result = {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32603, 'message': 'Internal error'}}
        if result is not None:
            print(json.dumps(result, ensure_ascii=True), flush=True)


if __name__ == '__main__':
    main()
