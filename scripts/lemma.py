#!/usr/bin/env python3
"""English lemmatizer for the photo-to-bilingual-reader pipeline.

Maps a surface word form to the headword a dictionary would use, so that a tap
on "running" or "mice" still finds the textbook entry "run" / "mouse".

Word-list validation: if a system word list exists it is used to pick the right
candidate; otherwise pass `known` (the headwords of your lexicon) to lemma().
Run this file directly to see which word list was picked up.
"""
import os
import re
import sys

WORDLIST_ENV = 'PBR_WORDLIST'
WORDLIST_CANDIDATES = [
    '/usr/share/dict/words',
    '/usr/share/dict/american-english',
    '/usr/share/dict/british-english',
]


def _bundled_wordlist():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(here), 'assets', 'wordlist.txt')


def load_words():
    """Return (set_of_words, source_path_or_None)."""
    paths = []
    env = os.environ.get(WORDLIST_ENV)
    if env:
        paths.append(env)
    paths.append(_bundled_wordlist())
    paths.extend(WORDLIST_CANDIDATES)
    for p in paths:
        if p and os.path.isfile(p):
            words = set()
            with open(p, encoding='utf-8', errors='ignore') as f:
                for line in f:
                    w = line.strip().lower()
                    if w:
                        words.add(w)
            if words:
                return words, p
    return set(), None


WORDS, WORDLIST_SOURCE = load_words()

IRREG = {}
def irr(base, *forms):
    for f in forms: IRREG[f] = base
    IRREG[base] = base

irr('be','am','is','are','was','were','been','being')
irr('have','has','had','having')
irr('do','does','did','done','doing')
irr('go','goes','went','gone','going')
irr('say','says','said','saying')
irr('make','makes','made','making')
irr('take','takes','took','taken','taking')
irr('come','comes','came','coming')
irr('see','sees','saw','seen','seeing')
irr('know','knows','knew','known','knowing')
irr('get','gets','got','gotten','getting')
irr('give','gives','gave','given','giving')
irr('find','finds','found','finding')
irr('think','thinks','thought','thinking')
irr('tell','tells','told','telling')
irr('become','becomes','became','becoming')
irr('leave','leaves','left','leaving')
irr('feel','feels','felt','feeling')
irr('put','puts','putting')
irr('bring','brings','brought','bringing')
irr('begin','begins','began','begun','beginning')
irr('keep','keeps','kept','keeping')
irr('hold','holds','held','holding')
irr('write','writes','wrote','written','writing')
irr('stand','stands','stood','standing')
irr('hear','hears','heard','hearing')
irr('let','lets','letting')
irr('mean','means','meant','meaning')
irr('set','sets','setting')
irr('meet','meets','met','meeting')
irr('run','runs','ran','running')
irr('pay','pays','paid','paying')
irr('sit','sits','sat','sitting')
irr('speak','speaks','spoke','spoken','speaking')
irr('lie','lies','lay','lain','lying')
irr('lead','leads','led','leading')
irr('read','reads','reading')
irr('grow','grows','grew','grown','growing')
irr('lose','loses','lost','losing')
irr('fall','falls','fell','fallen','falling')
irr('send','sends','sent','sending')
irr('build','builds','built','building')
irr('understand','understands','understood','understanding')
irr('draw','draws','drew','drawn','drawing')
irr('break','breaks','broke','broken','breaking')
irr('spend','spends','spent','spending')
irr('cut','cuts','cutting')
irr('rise','rises','rose','risen','rising')
irr('drive','drives','drove','driven','driving')
irr('buy','buys','bought','buying')
irr('wear','wears','wore','worn','wearing')
irr('choose','chooses','chose','chosen','choosing')
irr('seek','seeks','sought','seeking')
irr('fight','fights','fought','fighting')
irr('throw','throws','threw','thrown','throwing')
irr('catch','catches','caught','catching')
irr('teach','teaches','taught','teaching')
irr('win','wins','won','winning')
irr('eat','eats','ate','eaten','eating')
irr('forget','forgets','forgot','forgotten','forgetting')
irr('hide','hides','hid','hidden','hiding')
irr('shoot','shoots','shot','shooting')
irr('sell','sells','sold','selling')
irr('steal','steals','stole','stolen','stealing')
irr('sweep','sweeps','swept','sweeping')
irr('swim','swims','swam','swum','swimming')
irr('swing','swings','swung','swinging')
irr('wake','wakes','woke','woken','waking')
irr('bear','bears','bore','borne','bearing')
irr('beat','beats','beaten','beating')
irr('bend','bends','bent','bending')
irr('blow','blows','blew','blown','blowing')
irr('burn','burns','burnt','burned','burning')
irr('burst','bursts','bursting')
irr('can','could')
irr('may','might')
irr('shall','should')
irr('will','would')
irr('child','children')
irr('man','men')
irr('woman','women')
irr('foot','feet')
irr('tooth','teeth')
irr('mouse','mice')
irr('life','lives')
irr('knife','knives')
irr('wife','wives')
irr('leaf','leaves')
irr('half','halves')
irr('shelf','shelves')
irr('wolf','wolves')
irr('thief','thieves')
irr('loaf','loaves')
irr('calf','calves')
irr('elf','elves')
irr('self','selves')
irr('potato','potatoes')
irr('tomato','tomatoes')
irr('hero','heroes')
irr('echo','echoes')
irr('criterion','criteria')
irr('phenomenon','phenomena')
irr('analysis','analyses')
irr('basis','bases')
irr('crisis','crises')
irr('thesis','theses')
irr('hypothesis','hypotheses')
irr('curriculum','curricula')
irr('stimulus','stimuli')
irr('alumnus','alumni')
irr('focus','foci')
irr('radius','radii')
irr('nucleus','nuclei')
irr('syllabus','syllabi')
irr('appendix','appendices')
irr('index','indices')
irr('matrix','matrices')
irr('axis','axes')
irr('ox','oxen')
irr('goose','geese')
irr('cactus','cacti')
irr('fungus','fungi')
irr('bacterium','bacteria')
irr('genus','genera')
irr('good','better','best')
irr('bad','worse','worst')
irr('far','further','farther')
irr('little','less','least')
irr('many','more','most')
irr('much','more','most')
irr('old','elder','eldest')
irr('die','dice')
irr('penny','pence')
irr('person','people')
irr(' datum'.strip(),'data')

OVERRIDE = {}


def _keep(*words):
    for w in words:
        OVERRIDE[w] = w


def _to(base, *forms):
    for f in forms:
        OVERRIDE[f] = base


# words whose plural-looking shape must not be reduced
_keep('data', 'media', 'people', 'series', 'species', 'news', 'means', 'headquarters',
      'clothes', 'goods', 'thanks', 'odds', 'stairs', 'contents', 'regards', 'surroundings',
      'genius', 'status', 'campus', 'bus', 'plus', 'virus', 'bias', 'lens', 'atlas', 'gas',
      'chorus', 'yes', 'always', 'perhaps', 'sometimes', 'often', 'this', 'thus', 'his',
      'its', 'as', 'us', 'u.s.', 'united', 'hp', 'ibm', 'iq', 'cv', 'tv', 'ceo',
      'english', 'polish', 'hebrew', 'jewish', 'catholic', 'american', 'british',
      'canadian', 'chinese', 'mandarin', 'french', 'german', 'european', 'olympic',
      'paralympic')
_to('be', 'is', 'was')
_to('have', 'has')
_to('do', 'does')
_to('go', 'goes')
_to('other', 'others')
_to('little', 'less')
_to('state', 'states')
_to('ceo', 'ceos')
_to('olympic', 'olympics')
_to('paralympic', 'paralympics')
_to('genius', 'geniuses', 'genii')


# Lexicalised adjectives / nouns that must stay their own headword.
KEEP = set("""
anonymous according awareness greatness homeless courageous helpless helplessness
fairness goodness jobless powerless limitless relentless nervous virtuous various
morning thing underlying cycling nursing racing fixed interesting complicated
concerned convinced contented celebrated renowned reserved detailed beloved blessed
amusing annoying astounding comforting compelling daunting dying lasting overwhelming
stunning pre-installed whereabouts endless countless self-confidence self-examination
well-known big-name larger-than-life mind-boggling history-steeped steroid-enhanced
self-dealing high-profile small-scale student-led campus-wide university-wide head-on
co-found once-in-a-lifetime check-list flat-screen all-star
means series species news odds thanks contents clothes goods surroundings regards
status campus bus plus virus bias lens atlas gas chorus this thus his its as us
perhaps sometimes often unless nevertheless nonetheless whereas throughout without
within upon during against among amongst towards afterwards afterward others another
other ourselves themselves himself herself myself yourself itself oneself something
anything everything nothing someone anyone everyone nobody somebody whatever whenever
wherever however moreover therefore furthermore indeed instead otherwise meanwhile
almost already also although though because since until till while whilst whether
either neither both each every such what which who whom whose when where why how than
then here there now today tonight tomorrow yesterday ago yet still just only even ever
never once twice again very too quite rather really actually simply mostly mainly nearly
hardly barely scarcely entirely totally wholly fully partly largely widely deeply highly
strongly closely clearly obviously apparently arguably commonly typically usually
generally frequently rarely seldom constantly continually continuously regularly
eventually ultimately finally initially originally previously formerly recently lately
currently presently immediately instantly suddenly abruptly quickly rapidly slowly
gradually steadily calmly quietly silently loudly softly carefully seriously severely
dramatically shockingly horrifying surprisingly interestingly importantly significantly
particularly especially specifically namely chiefly primarily principally virtually
practically essentially basically fundamentally inherently intrinsically necessarily
inevitably unavoidably certainly surely definitely absolutely exactly precisely
approximately roughly about around between beyond above below behind beside besides
beneath underneath inside outside onto into through across along before after despite
regardless except unlike like alike likely unlikely english polish hebrew jewish catholic
american british canadian chinese mandarin french german european olympic olympics
paralympic paralympics hp ibm iq cv tv united states ceo ceos data media people
genius geniuses
alter attacker customer follower garner grader her honest inner latter leader letter
lesser litter matter modest mother mugger number observer offer paper peer player power
rescuer researcher sheer shredder teacher test typewriter under west worker
decision-making
feed need seed speed weed deed bleed indeed proceed exceed greed
los principled overshorts two-thirds later
""".split())

JUNK = set("""
rais longe gaine teache passe pape pow shee unde lat les mat moth lit alt hone mode
numb pee mugg serf custom dos das yeas ye te wee offe greate smalle
confronte mattere offere responde teste calle
""".split())

def candidates(w):
    """Inflectional reduction only, in linguistic priority order.
    Derivational suffixes (-ness/-ment/-tion/...) are left alone because those
    words are legitimate dictionary headwords."""
    c = []
    def doubled(stem_end):
        # Final f/l/s/z double lexically (call, pass, stuff), so undoubling them
        # would invent a stem; only p/t/b/d/g/m/n/r double as an inflection.
        return (len(w) > stem_end + 2 and w[-stem_end-1] == w[-stem_end-2]
                and w[-stem_end-1] not in 'aeioulsfz')
    if w.endswith('ies') and len(w) > 4: c.append(w[:-3]+'y')
    if w.endswith(('ches','shes','sses','xes','zes')): c.append(w[:-2])
    if w.endswith('ses') and len(w) > 4: c += [w[:-2], w[:-1]]
    if w.endswith('s') and not w.endswith(('ss','us','is','ous','as','ics')): c.append(w[:-1])
    if w.endswith('ied') and len(w) > 4: c.append(w[:-3]+'y')
    if w.endswith('ed'):
        if doubled(2): c.append(w[:-3])
        c += [w[:-1], w[:-2]]
    if w.endswith('ing'):
        if doubled(3): c.append(w[:-4])
        c += [w[:-3]+'e', w[:-3]]
    if w.endswith('ier') and len(w) > 4: c.append(w[:-3]+'y')
    if w.endswith('er'):
        if doubled(2): c.append(w[:-3])
        c += [w[:-1], w[:-2]]
    if w.endswith('iest') and len(w) > 5: c.append(w[:-4]+'y')
    if w.endswith('est'):
        if doubled(3): c.append(w[:-4])
        c += [w[:-2], w[:-3]]
    out = []
    for x in c:
        if x and x not in out: out.append(x)
    return out

def lemma(w, known=None):
    """Return the headword for surface form `w`.

    `known` is an optional set of headwords (e.g. your lexicon heads) used to
    validate candidates when no system word list is available.
    """
    w = w.lower().strip("-'\u2019")
    if not w:
        return w
    if w.endswith(("'s", "\u2019s")):
        return lemma(w[:-2], known)
    for suf, n in (("'m", 2), ("\u2019m", 2), ("'re", 3), ("\u2019re", 3),
                   ("'ll", 3), ("\u2019ll", 3), ("'ve", 3), ("\u2019ve", 3),
                   ("'d", 2), ("\u2019d", 2)):
        if w.endswith(suf) and len(w) > n:
            return w[:-n]
    if w in {"can't", "can\u2019t", "cannot"}:
        return 'can'
    if w in {"won't", "won\u2019t"}:
        return 'will'
    if w in {"shan't", "shan\u2019t"}:
        return 'shall'
    if w in {"ain't", "ain\u2019t"}:
        return 'be'
    if w.endswith(("n't", "n\u2019t")):
        return {'don': 'do', 'does': 'do', 'did': 'do', 'is': 'be', 'are': 'be', 'was': 'be',
                'were': 'be', 'has': 'have', 'have': 'have', 'had': 'had', 'can': 'can',
                'could': 'can', 'will': 'will', 'would': 'will', 'should': 'shall',
                'shall': 'shall', 'might': 'may', 'may': 'may', 'must': 'must',
                'need': 'need', 'ought': 'ought', 'used': 'use'}.get(w[:-3], w[:-3])
    if w in OVERRIDE:
        return OVERRIDE[w]
    if w in IRREG:
        return IRREG[w]
    if w in KEEP:
        return w
    cands = candidates(w)
    valid = [c for c in cands if c in WORDS and c not in JUNK]
    if valid:
        return valid[0]
    if w in WORDS:
        return w
    if known:
        kvalid = [c for c in cands if c in known and c not in JUNK]
        if kvalid:
            return kvalid[0]
        if w in known:
            return w
    if cands:
        return cands[0]
    return w


TOKEN = re.compile(r"[A-Za-z\u00c0-\u024f][A-Za-z\u00c0-\u024f'\u2019\-]*")


def tokenize(text):
    return [m.group(0) for m in TOKEN.finditer(text)]


if __name__ == '__main__':
    print('word list: %s' % (WORDLIST_SOURCE or 'NONE (lemma quality reduced)'))
    print('words loaded: %d' % len(WORDS))
    if not WORDS:
        print('hint: set %s=/path/to/wordlist.txt, or place assets/wordlist.txt '
              '(e.g. /usr/share/dict/words on macOS, wamerican on Debian/Ubuntu)' % WORDLIST_ENV)
    probes = sys.argv[1:] or ['running', 'mice', 'studies', 'handed', 'better', 'analyses']
    for p in probes:
        print('%s -> %s' % (p, lemma(p)))
