"""Stages: research -> outline -> script (draft per chapter + polish pass)."""
import json
from pipeline.core import CONFIG, Video, llm, extract_json, prompt_file

SYSTEM = None

def _system():
    global SYSTEM
    SYSTEM = SYSTEM or prompt_file("system")
    return SYSTEM


def research(v: Video):
    topic = v.state["topic"]
    notes = llm(prompt_file("research", topic=topic), system=_system(), web_search=True,
                max_tokens=12000, video=v)
    v.path("research.md").write_text(notes)


def outline(v: Video):
    vc = CONFIG["video"]
    total = vc["target_minutes"] * vc["words_per_minute"]
    out = llm(prompt_file("outline", topic=v.state["topic"], total_words=total,
                          research=v.path("research.md").read_text()), system=_system(), video=v)
    v.write_json("outline.json", extract_json(out))


def script(v: Video):
    research = v.path("research.md").read_text()
    ol = v.read_json("outline.json")
    ol_text = json.dumps(ol, indent=1)
    prev_tail, summaries = "(this is the opening chapter - start with the hook: " + ol["hook"] + ")", []
    for ch in ol["chapters"]:
        f = v.path("script", f"ch{ch['n']:02d}.md")
        if not f.exists():  # resumable per chapter
            draft = llm(prompt_file("chapter", n=ch["n"], title=ch["title"], goal=ch["goal"],
                                    beats="\n".join(f"- {b}" for b in ch["beats"]), words=ch["words"],
                                    prev_tail=prev_tail, outline=ol_text, research=research),
                        system=_system(), video=v)
            final = llm(prompt_file("polish", n=ch["n"], text=draft, research=research,
                                    earlier="\n".join(summaries) or "(none)"), system=_system(), video=v)
            f.write_text(final)
            v.log(f"chapter {ch['n']} written ({len(final.split())} words)")
        text = f.read_text()
        prev_tail = " ".join(text.split()[-80:])
        summaries.append(f"Ch{ch['n']} {ch['title']}: " + " ".join(text.split()[:60]) + " ...")
