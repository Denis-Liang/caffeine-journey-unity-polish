"""Compile subtitle articulation from CMUdict 1.1.3 and pypinyin 0.55.0.
Use pip --target and pass that directory via --lexicons. Neither dependency ships in the game.
"""
import argparse,re,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def digest(s):
    h=2166136261
    data=s.encode('utf-16le')
    for i in range(0,len(data),2):h=((h^(data[i]+256*data[i+1]))*16777619)&0xffffffff
    return format(h,'08x')
def punct(c):
    if c in '.!?。！？':return 'Q'
    if c in ':;：；':return 'P'
    return 'p' if c in ',，、…—' else ''
def mandarin(s,romanize):
    cues=[]
    for p in romanize(s,errors=lambda text:list(text)):
        if not(p.isascii() and p.isalpha()):cues.append(punct(p));continue
        p=p.lower()
        if p.startswith(('b','p','m')):cues.append('b')
        elif p.startswith('f'):cues.append('f')
        elif p.startswith(('j','q','x','zh','ch','sh','z','c','s')):cues.append('s')
        final=next((f for seq,f in [('ao','ao'),('ai','ai'),('ei','ei'),('ou','ou'),('a','a'),('o','o'),('u','u'),('v','u'),('e','e')] if seq in p),'i')
        cues.append(final)
        if p.endswith(('n','ng')):cues.append('n')
    return ''.join(cues)
def english(text,lookup):
    cues=[]
    vowel=dict(AA='a',AE='a',AH='e',AO='o',AW='au',AY='ai',EH='e',ER='e',EY='ei',IH='i',IY='i',OW='ou',OY='oi',UH='u',UW='u')
    for token in re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)*|[^\w\s]",text):
        if not token[0].isalpha():cues.append(punct(token));continue
        phones=lookup.get(token.lower().replace('’',"'"),[])
        if not phones:cues.extend(re.findall('[aeiou]',token.lower()) or ['e'])
        for sound in phones:
            s=sound.rstrip('012')
            if s in vowel:cues.append(vowel[s])
            elif s in ('P','B','M'):cues.append('b')
            elif s in ('F','V'):cues.append('f')
            elif s in ('S','Z','SH','ZH','CH','JH'):cues.append('s')
            elif s in ('R','W'):cues.append('w')
            elif s in ('N','NG','L','TH','DH'):cues.append('n')
        cues.append(' ')
    return ''.join(cues).strip()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--lexicons',type=Path,required=True);args=ap.parse_args()
    sys.path.insert(0,str(args.lexicons));from pypinyin import lazy_pinyin
    lookup={}
    for row in (args.lexicons/'cmudict/data/cmudict.dict').read_text(encoding='utf8').splitlines():
        parts=row.partition('#')[0].split()
        if len(parts)>1 and '(' not in parts[0]:lookup.setdefault(parts[0],parts[1:])
    graph=json.loads((ROOT/'UnityRemake/Assets/Resources/JourneyGraph.json').read_text(encoding='utf-8-sig'));result={}
    for node in graph['nodes']:
        for variant in node.get('line',[]):
            for lang in ('en','zh'):
                s=variant.get(lang,'').strip()
                if s and not s.startswith('{'):result[digest(s)]=mandarin(s,lazy_pinyin) if lang=='zh' else english(s,lookup)
    out=ROOT/'UnityRemake/Assets/Resources/FacialPhrasing.txt'
    out.write_text(''.join(k+'\t'+v+'\n' for k,v in sorted(result.items())),encoding='utf8')
    print(len(result),'distinct phrase variants;',out.stat().st_size,'bytes')
if __name__=='__main__':main()
