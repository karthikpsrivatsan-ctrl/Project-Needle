"""python build.py dataset.zip — standard library only, Python 3.10+"""

import csv, zipfile, re, json, sys, io, collections
from pathlib import Path

rules = [
    # name, type, pattern, proposed test, additional business measure
    (
        "Construction failure",
        "Check",
        r"(?:seam|hem|stitching|zipper|button|strap)s? (?:was |were |has |had |is |started to )?(?:broke\w*|fell off|came off|came (?:apart|undone|loose)|split|ripp?ed|unravel\w*|tore|popped off|stuck)|fell apart|seams? (?:were |was )?poorly done|poorly (?:made|constructed|sewn)|ripped at|hole in the (?:seam|fabric|sleeve)",
        "Inspect seam strength, fasteners and stitching on the exact variants cited. Request batch IDs before supplier escalation.",
        "Failed inspections per 100 units",
    ),
    (
        "After washing or wear",
        "Check",
        r"shrank|shrunk|pilled|pilling after|faded after|lost (?:its |the )?shape|stretched out after|after (?:just |only )?(?:one |the first |a single |1 )?(?:wash|wear)\b.{0,30}(?:hole|rip|fell apart|unravel)",
        "Reproduce the change with label-compliant wash and wear tests. Compare fabric lots.",
        "Change in dimensions after three washes",
    ),
    (
        "Thin or sheer fabric",
        "Check",
        r"(?:too |very |so |quite |a bit |a little |completely |extremely |slightly |rather |pretty )(?:sheer|thin|transparent|see[- ]through)|(?:need|needs|needed|requires) (?:to wear )?(?:a |an )?(?:cami|slip|lining)|can see (?:my|your) (?:bra|underwear)",
        "Check opacity by colour under daylight. Trial a lined version alongside clearer photos.",
        "Opacity complaints per 100 reviews",
    ),
    (
        "Uncomfortable feel",
        "Check",
        r"\b(?:itchy|scratchy|stiff and uncomfortable|rough against|irritated my|uncomfortable to wear|too scratchy)\b",
        "Check fabric finish and seam contact in a wear panel before changing materials.",
        "Wear-test discomfort reports",
    ),
    (
        "Runs small",
        "Check",
        r"\b(?:runs?|ran|running) (?:a (?:little|bit) |very |really |too |slightly |extremely |quite |way )?(?:small|tight|narrow)\b|\btoo (?:small|tight|narrow)\b|smaller than (?:expected|usual)|(?:had|needed) to size up",
        "Measure the tight area against the size chart. Pilot garment measurements and fit guidance before regrading.",
        "Size-related exchanges per 100 orders",
    ),
    (
        "Runs large",
        "Check",
        r"\b(?:runs?|ran|running) (?:a (?:little|bit) |very |really |too |slightly |extremely |quite |way )?(?:large|big|huge|wide)\b|\btoo (?:big|large|wide|baggy)\b|larger than (?:expected|usual)|(?:had|needed) to size down",
        "Compare actual garment width with the size guide. Test an oversized-fit note and model measurements.",
        "Size-related exchanges per 100 orders",
    ),
    (
        "Too short",
        "Check",
        r"\btoo short\b|shorter than (?:expected|pictured|i (?:expected|wanted))",
        "Check hem or sleeve context. Test a longer length option with customers before adding inventory.",
        "Length-related exchanges by variant",
    ),
    (
        "Too long",
        "Check",
        r"\btoo long\b|longer than (?:expected|pictured|i (?:expected|wanted))",
        "Identify which length is involved. Test inseam or garment-length filters and a petite option.",
        "Length-related exchanges by variant",
    ),
    (
        "Photo mismatch",
        "Check",
        r"(?:nothing like|different (?:from|than)|unlike|darker than|lighter than) (?:the )?(?:photo|picture|image|model)|not as pictured|not (?:the same |as )?colou?r (?:as |i )",
        "Audit colour accuracy, fit photos and product copy against a physical sample. Test revised images.",
        "Mismatch reports per 100 reviews",
    ),
    (
        "Fit praise or true to size",
        "Keep",
        r"(?:very|so|super|really|extremely|quite|surprisingly|most|incredibly) flattering|fits? (?:me )?(?:perfectly|beautifully|like a glove|like a dream)|perfect fit|fits? true to size",
        "Preserve the best-supported cuts. Compare fit-panel scores before changing patterns.",
        "Positive fit mentions per 100 reviews",
    ),
    (
        "Softness & comfort",
        "Keep",
        r"(?:very|so|super|really|extremely|incredibly|quite) (?:soft|comfy|comfortable)|soft and (?:comfy|comfortable|cozy)|comfortable and soft",
        "Capture material and finishing specifications. Compare substitute fabrics in a blinded wear test.",
        "Comfort preference in a wear test",
    ),
    (
        "Design & colour",
        "Keep",
        r"(?:love|adore|loved) (?:the |this |its )?(?:colou?r|pattern|print|design|detail|cut|style)|beautiful (?:colou?r|print|pattern|design|detail)|gorgeous (?:colou?r|print|pattern|design)",
        "Preserve the praised detail and show it clearly on product pages. Test new colourways separately.",
        "Preference for the existing design",
    ),
    (
        "Versatility",
        "Keep",
        r"dress (?:it |this )?up or down|dressed up or down|goes with everything|very versatile|so versatile",
        "Show two real use cases in styling photos. Test whether shoppers find them helpful.",
        "Product-page helpfulness",
    ),
    (
        "Pockets",
        "Request",
        r"(?:wish|wished|would love|would be (?:perfect|better)|needs?|should have|if only).{0,38}\bpockets?\b",
        "Verify that customers want pockets added or changed. Test a sample with usable pockets against the existing cut.",
        "Prototype preference and pocket usability",
    ),
    (
        "More colours",
        "Request",
        r"(?:wish|please|would love|want|hoping|hope|make|bring|offer).{0,48}(?:more|other|additional|different) colou?rs?",
        "Collect colour preferences through a waitlist before committing stock.",
        "Waitlist conversion by colour",
    ),
    (
        "Length options",
        "Request",
        r"(?:wish|would love|if only|please|hope|would be perfect).{0,45}(?:longer|shorter|petite|tall size|tall length)",
        "Separate requests for shorter and longer cuts. Test variant demand with a fit panel.",
        "Preference by requested length",
    ),
    (
        "Delight",
        "Emotion",
        r"\bi (?:absolutely |really |just |totally )?(?:love|adore) (?:this|these|it|them)\b|so happy|thrilled|obsessed with|couldn.t be happier",
        "",
        "",
    ),
    (
        "Disappointment",
        "Emotion",
        r"\bdisappointed\b|\bdisappointing\b|such a disappointment|really wanted to love|sadly|so bummed|let down",
        "",
        "",
    ),
    (
        "Frustration",
        "Emotion",
        r"\bfrustrat(?:ed|ing)\b|\bannoy(?:ed|ing)\b|so angry|fed up|drives me crazy",
        "",
        "",
    ),
    (
        "Return language",
        "Intent",
        r"\b(?:returning (?:it|this|them|these)|returned (?:it|this|them|these)|(?:will|must|have to|had to|going to|need to|plan to) return\b|sent (?:it |them |this )?back|sending (?:it |them |this )?back|going back\b)",
        "",
        "",
    ),
    (
        "Repeat purchase cues",
        "Intent",
        r"(?:bought|ordered|purchased|buying|ordering) (?:a second|another|two more|a third|one more)|would buy (?:it |them |this )?again|buying more",
        "",
        "",
    ),
]
patterns = [re.compile(r"\b(?:" + r[2] + r")", re.I) for r in rules]


def extract(t):
    out = []
    for i, pat in enumerate(patterns):
        for m in pat.finditer(t):
            prefix = t[max(0, m.start() - 40) : m.start()]
            if re.search(
                r"\b(?:not|never|no|isn.t|wasn.t|aren.t|weren.t|doesn.t|don.t|didn.t|won.t|without|hasn.t|haven.t|avoid|worried|afraid|fear|concerned)(?:\s+\w+){0,3}\s*$",
                prefix,
                re.I,
            ):
                continue
            out.append([i, m.group()])
            break
    return out


assert not extract("Not too small and not itchy.")
assert [
    i
    for i, _ in extract("I love the print but it runs small. Sadly I had to return it.")
] == [4, 11, 17, 19]
z = zipfile.ZipFile(sys.argv[1])
rows = []
seen = set()
for r in csv.DictReader(
    io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig")
):
    t = r["Review Text"]
    c = r["Class Name"]
    p = r["Clothing ID"]
    if not t or not c or (p, t) in seen:
        continue
    seen.add((p, t))
    rows.append(
        [int(r[""]), c, p, int(r["Rating"]), int(r["Recommended IND"]), t, extract(t)]
    )
print(len(rows), flush=True)
payload = json.dumps(
    [[[a, b, d, e] for a, b, _, d, e in rules], rows],
    ensure_ascii=False,
    separators=(",", ":"),
).replace("<", r"\u003c")
Path("data.tmp").write_text(payload, encoding="utf8")
if Path("template.html").exists():
    Path("Needle-Voice.html").write_text(
        Path("template.html").read_text(encoding="utf8").replace("DATA_HERE", payload),
        encoding="utf8",
    )
