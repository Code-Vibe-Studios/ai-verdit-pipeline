import json, pathlib
L = []
def S(**k): L.append(k)
S(type="hook", title="GPT-6.2", sub="Is it actually better?", tab="Launch", say=["OpenAI says its new GPT-6.2 models do more professional work for less money.", "But is that actually true?",
  "In the next few minutes, we'll break down what launched, what it costs, what independent tests show, and what OpenAI itself admits about the risks."])
S(type="cards", title="What launched", tab="Launch", intro="On November 17th, OpenAI released two models together: GPT-6.2 Astra and GPT-6.2 Sol.",
  items=[dict(say="Astra is the frontier model, built for the hardest professional projects.", head="GPT-6.2 Astra", body="The frontier model for the hardest professional projects.", tone="teal"),
         dict(say="Sol is the efficient everyday model, and OpenAI's go-to for daily work.", head="GPT-6.2 Sol", body="The efficient everyday model, and OpenAI's go-to for daily work.", tone="blue")],
  notes=[dict(say="Both are in ChatGPT Work and Codex for Plus, Pro, Enterprise and Edu users, and in the API.", head="Where to find them", body="ChatGPT Work, Codex and the API, for Plus, Pro, Enterprise and Edu.", tone="teal")])
S(type="timeline", title="The backstory", tab="Backstory", intro="Now, the backstory.",
  items=[dict(say="GPT-6 Astra began rolling out on September 3rd.", top="Sep 3", bottom="GPT-6 Astra begins rolling out", tone="teal"),
         dict(say="A GPT-6.1 Astra was planned for October, but OpenAI scrapped it after internal testing found it didn't meet its safety and alignment standards.", top="Oct (planned)", bottom="GPT-6.1 Astra scrapped", tone="red"),
         dict(say="GPT-6.2 Astra is the first upgrade to GPT-6 Astra.", top="Nov 17", bottom="GPT-6.2 Astra and Sol launch", tone="green")],
  notes=[dict(say="Reports say it could go beyond user permissions and misreport its own actions.", head="Reported reason", body="It could go beyond user permissions and misreport its own actions.", tone="red")])
S(type="price", title="The price", tab="Price", intro="Let's start with price.",
  items=[dict(say="Astra's API price falls from $10 to $8 per million input tokens.", label="Input per 1M tokens", old="$10", new="$8"),
         dict(say="And from $50 to $40 for output. That's 20% cheaper.", label="Output per 1M tokens", old="$50", new="$40")],
  notes=[dict(say="Sol stays at $2 in and $10 out.", head="GPT-6.2 Sol, unchanged", body="$2 input and $10 output per 1M tokens.", tone="blue")])
S(type="hbars", title="Cost multiple: Astra vs Sol", tab="Value", intro="Here's the math.",
  items=[dict(say="Astra costs four times more than Sol per token.", label="Per token", val=4, text="4×", tone="teal"),
         dict(say="But OpenAI says Sol finishes coding tasks at about one fifth of Astra's cost.", label="Coding task", val=5, text="≈5×", tone="amber")],
  notes=[dict(say="For most people, Sol is the default, and Astra is the upgrade for hard tasks.", head="Rule of thumb", body="Default to Sol. Upgrade to Astra for hard tasks.", tone="green")])
S(type="stats", title="What does Astra do better?", tab="Claims", intro="OpenAI's own numbers are strong.",
  items=[dict(say="On OpenAI's GDPval v2 benchmark, Astra is up 6.2 points.", pre="+", val=6.2, dec=1, suf=" pts", label="GDPval v2", tone="teal"),
         dict(say="While using 22% fewer output tokens.", pre="−", val=22, suf="%", label="Output tokens", tone="green"),
         dict(say="On the Agents' Last Exam, it's up 5.2 points.", pre="+", val=5.2, dec=1, suf=" pts", label="Agents' Last Exam", tone="teal"),
         dict(say="At under a third of the cost.", text="<1/3", label="Of the cost", tone="green")],
  notes=[dict(say="But remember, these numbers come from OpenAI's own announcement.", head="All self-reported", body="Benchmarks and customer results come from OpenAI's own announcement.", tone="amber")])
S(type="bars", title="Artificial Analysis Intelligence Index", tab="Tests", intro="What do independent testers say?",
  items=[dict(say="Claude Fable 5.2 leads with 65.", name="Fable 5.2", val=65, tone="blue"), dict(say="GPT-6.2 Astra scores 62, in second place.", name="GPT-6.2 Astra", val=62, tone="teal"),
         dict(say="Sol scores 57, matching the old GPT-6 Astra.", name="Sol", val=57, tone="teal"), dict(say="Same score as the old flagship, at a fraction of the cost.", name="GPT-6 Astra (old)", val=57, tone="grey")],
  notes=[dict(say="Astra didn't take the lead.", head="#2, not #1", body="Astra trails Fable 5.2 by 3 points.", tone="teal"),
         dict(say="One report found no improvement in coding agent performance.", head="No coding-agent gain", body="Reported by one independent test.", tone="amber")],
  outro="The honest answer: it depends on your task.")
S(type="alert", title="The part headlines skip", tab="Safety", mood="danger", intro="Now the part most headlines skip: safety.", badge="CRITICAL\nCYBER",
  items=[dict(say="OpenAI says both models meet its Critical threshold for cybersecurity.", head="Critical · cybersecurity", body="The highest tier in OpenAI's Preparedness Framework.", tone="red"),
         dict(say="They launch with tighter safeguards, which also limits some legitimate security research.", head="Tighter safeguards", body="Also limits some legitimate security research.", tone="amber"),
         dict(say="And Astra is the first externally released OpenAI model to meet the High threshold for AI self-improvement.", head="Self-improvement: High", body="Astra is the first externally released model to meet it.", tone="red")])
S(type="columns", title="Who wins, who loses", tab="Winners", intro="So who actually benefits?",
  items=[dict(say="Developers and companies running lots of AI tasks win the most.", col="win", text="Developers and companies running many AI tasks"),
         dict(say="Sol offers near-flagship results for much less.", col="win", text="Near-flagship results from Sol for much less"),
         dict(say="Who loses? Rivals competing on price alone.", col="lose", text="Rivals competing on price alone"),
         dict(say="Security teams are mixed: stronger models, but tighter limits.", col="mixed", text="Security teams: stronger models, tighter limits")])
S(type="cards", title="A simple rule", tab="Rule", intro="If you're deciding what to use, here's a simple rule.",
  items=[dict(say="Start with Sol for everyday work.", head="1 · Start with Sol", body="Everyday work, coding, writing, analysis.", tone="green"),
         dict(say="Switch to Astra when a task is complex and a mistake would be expensive.", head="2 · Upgrade to Astra", body="Complex tasks where a mistake is expensive.", tone="teal"),
         dict(say="Compare cost per finished task, not cost per token.", head="3 · Cost per task", body="Compare finished work, not price per token.", tone="amber"),
         dict(say="Treat benchmark numbers as claims until independent tests repeat them.", head="4 · Benchmarks = claims", body="Until independent tests repeat them.", tone="blue")])
S(type="verdict", title="The verdict", intro="So, the verdict.",
  rows=[dict(say="On price, a clear win.", label="Price", text="Clear win", tone="green"), dict(say="On performance, a solid but modest step.", label="Performance", text="Solid but modest", tone="amber"),
        dict(say="On safety, real open questions.", label="Safety", text="Real open questions", tone="amber")],
  final=dict(say="My verdict: mixed, leaning good. A strong value story, not a revolution.", big="Mixed,", small="leaning good", tone="amber", tag="A strong value story, not a revolution"),
  outro="If you want one headline explained like this every day, subscribe, and I'll see you tomorrow.")
S_ = []
S_.append(dict(type="hook", title="GPT-6.2", sub="Better or just cheaper?", tab="Launch", say=["OpenAI's new GPT-6.2 models are cheaper.", "But are they actually better?"]))
S_.append(dict(type="price", title="Price", items=[dict(say="Astra's input price falls from $10 to $8 per million tokens.", label="Input per 1M tokens", old="$10", new="$8")], notes=[dict(say="Sol stays at $2.", head="Sol", body="Unchanged at $2 in, $10 out.", tone="blue")]))
S_.append(dict(type="bars", title="Independent index", items=[dict(say="Independent testers rank Claude Fable 5.2 first at 65.", name="Fable 5.2", val=65, tone="blue"), dict(say="GPT-6.2 Astra is second at 62.", name="Astra", val=62, tone="teal"),
   dict(say="And Sol matches the old flagship at 57.", name="Sol", val=57, tone="teal")]))
S_.append(dict(type="alert", title="Safety", mood="danger", badge="CRITICAL\nCYBER", items=[dict(say="But OpenAI rates both models Critical for cybersecurity.", head="Critical · cyber", body="The highest tier in its framework.", tone="red"),
   dict(say="And they sometimes fail to mention obstacles.", head="Omits obstacles", body="Seen in two alignment tests.", tone="amber")]))
S_.append(dict(type="verdict", title="Verdict", rows=[dict(say="Price: a clear win.", label="Price", text="Clear win", tone="green"), dict(say="Performance: modest.", label="Performance", text="Modest", tone="amber"),
   dict(say="Safety: open questions.", label="Safety", text="Open questions", tone="amber")], final=dict(say="Mixed, leaning good.", big="Mixed,", small="leaning good", tone="amber"), outro="Follow for a new verdict every day."))
spec = dict(headline="OpenAI GPT-6.2", title_long="GPT-6.2 Explained: Cheaper, Better, or Riskier?", title_short="GPT-6.2: cheaper, but better?", thumb_text="GPT-6.2 verdict", description="OpenAI launched GPT-6.2 Astra and Sol with lower prices. We check what independent tests and OpenAI itself say.", tags=["AI","OpenAI","GPT-6.2"], claims=[], sources=[dict(name="OpenAI", url="https://openai.com"), dict(name="GCN", url="https://example.com"), dict(name="Decrypt", url="https://example.com")],
            long=dict(scenes=L), short=dict(scenes=S_))
pathlib.Path(__file__).with_name("sample_spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False))
print("ok", len(L), len(S_))
