import { useEffect, type ReactNode } from "react"
import { ArrowRight, CheckCircle2, FileText, FlaskConical, Github, Link2, Lock, TrendingDown } from "lucide-react"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"

const repo = "https://github.com/hulagerushikesh/visiontrack/blob/main"

function SectionHeading({ id, label, children }: { id: string; label?: string; children: ReactNode }) {
  return <h2 id={id} className="group scroll-mt-28 text-balance text-3xl font-semibold leading-tight tracking-[-.035em] text-slate-950 sm:text-4xl">
    {label && <span className="mb-3 block font-mono text-xs font-semibold uppercase tracking-[.16em] text-indigo-600">{label}</span>}
    {children}<a href={`#${id}`} aria-label="Link to this section" className="ml-2 inline-flex align-middle text-slate-300 opacity-0 transition hover:text-indigo-600 group-hover:opacity-100 focus:opacity-100"><Link2 className="size-4" /></a>
  </h2>
}

function Callout({ label, negative = false, children }: { label: string; negative?: boolean; children: ReactNode }) {
  return <aside className={cn("my-10 rounded-3xl border p-6 sm:p-8", negative ? "border-amber-200 bg-amber-50/80" : "border-indigo-200 bg-indigo-50/75")}>
    <div className={cn("flex items-center gap-2 font-mono text-[11px] font-semibold uppercase tracking-[.16em]", negative ? "text-amber-700" : "text-indigo-700")}>
      {negative ? <TrendingDown className="size-4" /> : <CheckCircle2 className="size-4" />}{label}
    </div>
    <div className="mt-4 text-[1.03rem] leading-8 text-slate-700">{children}</div>
  </aside>
}

function Table({ label, children }: { label: string; children: ReactNode }) {
  return <div className="my-9 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm" role="region" aria-label={label} tabIndex={0}>
    <div className="overflow-x-auto"><table className="w-full min-w-[620px] border-collapse text-left text-sm">{children}</table></div>
  </div>
}
const Th = ({ children, right = false }: { children: ReactNode; right?: boolean }) => <th className={cn("border-b border-slate-200 bg-slate-50 px-5 py-4 font-semibold text-slate-700", right && "text-right")}>{children}</th>
const Td = ({ children, right = false, good = false, warn = false }: { children: ReactNode; right?: boolean; good?: boolean; warn?: boolean }) => <td className={cn("border-b border-slate-100 px-5 py-4 text-slate-700", right && "text-right font-mono text-xs", good && "font-semibold text-emerald-700", warn && "font-semibold text-amber-700")}>{children}</td>

function Figure({ src, alt, caption, width, height }: { src: string; alt: string; caption: string; width: number; height: number }) {
  return <figure className="my-11 overflow-hidden rounded-3xl border border-slate-200 bg-white p-3 shadow-[0_24px_70px_-45px_rgba(30,41,59,.5)] sm:p-5">
    <img src={src} alt={alt} loading="lazy" width={width} height={height} className="h-auto w-full rounded-2xl" />
    <figcaption className="px-2 pb-1 pt-4 text-center text-sm leading-6 text-slate-500">{caption}</figcaption>
  </figure>
}

function Doc({ href, children }: { href: string; children: ReactNode }) {
  return <a href={`${repo}/${href}`} className="font-semibold text-indigo-600 underline decoration-indigo-200 underline-offset-4 hover:text-indigo-800">{children}</a>
}

const stats = [
  ["4 of 4", "traffic datasets had fewer missed vehicles with the gate off"],
  ["3 of 4", "passed the decision rule written before the test was run"],
  ["180", "crossings the gate cost in the official ByteTrack code, against 192 in VisionTrack"],
  ["71 of 556", "crossings still lost when the tracker was given human-checked boxes"],
] as const

export default function GateFinding() {
  useEffect(() => {
    const oldTitle = document.title
    const description = document.querySelector<HTMLMetaElement>('meta[name="description"]')
    const oldDescription = description?.content
    const canonical = document.querySelector<HTMLLinkElement>('link[rel="canonical"]')
    const oldCanonical = canonical?.href
    document.title = "A motion gate tuned for pedestrians loses vehicles — VisionTrack"
    if (description) description.content = "Four pre-registered line-crossing tests on fixed traffic cameras: switching off a pedestrian-tuned Kalman motion gate cut missed vehicles on all four, and the frozen rule passed on three."
    if (canonical) canonical.href = "https://visiontrack.hulage.in/research/motion-gate"
    return () => { document.title = oldTitle; if (description && oldDescription) description.content = oldDescription; if (canonical && oldCanonical) canonical.href = oldCanonical }
  }, [])

  return <>
    <header className="relative overflow-hidden border-b border-indigo-100 bg-gradient-to-br from-indigo-50 via-white to-cyan-50 px-5 pb-16 pt-32 lg:pb-20 lg:pt-40">
      <div className="soft-grid absolute inset-0 opacity-70" />
      <div className="orb -left-56 -top-56 bg-indigo-300/35" /><div className="orb -right-48 top-4 bg-cyan-200/45" />
      <div className="relative mx-auto max-w-5xl">
        <div className="flex flex-wrap items-center gap-3 font-mono text-[10px] font-semibold uppercase tracking-[.16em] text-indigo-600"><span className="rounded-full border border-indigo-100 bg-white/75 px-3 py-1.5">Research finding</span><span>Fixed traffic cameras</span><span>·</span><span>Updated 23 December 2026</span></div>
        <h1 className="mt-8 max-w-4xl text-balance text-5xl font-semibold leading-[1.02] tracking-[-.055em] text-slate-950 sm:text-7xl">A motion gate tuned for pedestrians <span className="gradient-text">loses vehicles.</span></h1>
        <p className="mt-8 max-w-3xl text-pretty text-xl leading-9 text-slate-600">Many trackers inherit one safety check from pedestrian tracking. On four public traffic-camera datasets, switching it off meant <strong className="font-semibold text-slate-900">fewer vehicles missed at the counting line</strong> every time. Here is what was tested, what held up, and what it does not show.</p>
        <div className="mt-9 flex flex-wrap items-center gap-x-6 gap-y-3 text-sm text-slate-500"><span className="flex items-center gap-2"><Lock className="size-4 text-indigo-500" />Rules fixed before each test</span><span className="flex items-center gap-2"><FlaskConical className="size-4 text-sky-500" />Replicated in a second tracker</span><span className="flex items-center gap-2"><TrendingDown className="size-4 text-amber-500" />The test that failed is reported too</span></div>
      </div>
    </header>

    <section className="border-b border-slate-200 bg-white/70"><div className="mx-auto grid max-w-7xl grid-cols-1 divide-y divide-slate-200 px-5 sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x lg:px-8">{stats.map(([n, l]) => <div className="px-5 py-7" key={n}><p className="gradient-text text-3xl font-bold tracking-tight">{n}</p><p className="mt-2 text-sm leading-6 text-slate-500">{l}</p></div>)}</div></section>

    <div className="mx-auto max-w-[760px] px-5 py-16 text-[1.05rem] leading-8 text-slate-700 lg:py-20">
      <article className="research-article">
        <section aria-labelledby="question">
          <SectionHeading id="question" label="The question">One setting, one count</SectionHeading>
          <p>A tracker follows each object from frame to frame. To avoid linking a box to the wrong object, many trackers use a <strong>motion gate</strong>: if a new box is too far from where the tracker expected the object, in position, size or shape, the link is refused. The gate's tolerances were set for people walking, whose boxes stay upright and change slowly.</p>
          <p>Cars near a traffic camera are different. Their boxes grow, shrink and change shape quickly as they approach and pass. When the gate refuses those links, the vehicle's track breaks, and at a counting line a broken track is a vehicle that is never counted. So the question was narrow: <em>with everything else unchanged, does switching the gate off change how many vehicles are missed?</em></p>
        </section>

        <section aria-labelledby="tests" className="mt-16">
          <SectionHeading id="tests" label="Four tests, rules first">Fewer misses on all four, a pass on three</SectionHeading>
          <p>Each test counted vehicles crossing a line and compared them one by one with crossings from human-checked labels. Before each test was run, the counting line, the matching rule and the pass/fail rule were written down and committed publicly. A pass needed fewer missed vehicles, only a small rise in false counts, and no camera, sequence or block of frames getting worse by more than a small amount fixed in advance.</p>
          <Table label="Four frozen line-crossing tests, gate on versus gate off">
            <thead><tr><Th>Dataset</Th><Th right>Vehicles crossing</Th><Th right>Missed: on → off</Th><Th right>False: on → off</Th><Th>Verdict</Th></tr></thead>
            <tbody>
              <tr><Td><Doc href="docs/GRAM_RTM_TEST_PROTOCOL.md">GRAM-RTM motorway</Doc></Td><Td right>502</Td><Td right>30 → 24</Td><Td right>2 → 1</Td><Td good>Supported</Td></tr>
              <tr><Td><Doc href="docs/SVMOT_GATE_TEST_PROTOCOL.md">SVMOT, 2 test scenes</Doc></Td><Td right>99</Td><Td right>23 → 4</Td><Td right>2 → 2</Td><Td good>Supported</Td></tr>
              <tr><Td><Doc href="docs/GRAM_RTM_URBAN1_TEST_PROTOCOL.md">GRAM-RTM Urban1</Doc></Td><Td right>272</Td><Td right>169 → 112</Td><Td right>8 → 13</Td><Td good>Supported</Td></tr>
              <tr><Td><Doc href="docs/REAL_TRAFFIC_EVIDENCE_GATE.md">RoundaboutHD, 3 cameras</Doc></Td><Td right>245</Td><Td right>69 → 22</Td><Td right>3 → 6</Td><Td warn>Not supported</Td></tr>
            </tbody>
          </Table>
          <p>RoundaboutHD failed on one rule: no camera was allowed to get worse at all, and one camera went from five errors to six. Misses there still fell from 69 to 22. The extra error came from one track that wobbled across the line three times in ten frames, a weakness of the simple counter used on that test. It stays reported as a fail, because that was the rule written in advance.</p>
          <Figure src="/assets/gate-missed-by-test.png" alt="Bar chart of missed crossings as a percentage of reference crossings for gate on, gate off and an aspect-free gate, on four frozen tests and two supporting checks" caption="Missed crossings as a share of all crossings. Left of the dashed line: the four frozen tests. Right: supporting checks on SVMOT. Gate off (blue) is lowest everywhere." width={1440} height={580} />
        </section>

        <section aria-labelledby="checks" className="mt-16">
          <SectionHeading id="checks" label="Trying to break it">Three checks that could have overturned it</SectionHeading>
          <p><strong>Is it just my code?</strong> The official ByteTrack code contains a gate function that its tracker never calls. Adding one call to it, in the same place VisionTrack uses its gate, cost <strong>180 crossings</strong> across the four datasets, against 192 in VisionTrack, and in the same direction on every one. The threshold for calling it a replication, fixed beforehand, was 96. <Doc href="docs/SECOND_TRACKER_PROTOCOL.md">Protocol and result</Doc>.</p>
          <p><strong>Is it just bad detections?</strong> On SVMOT the tracker was given the human-checked boxes instead of detector output. The gate still cost <strong>71 of 556</strong> crossings (76 missed with it, 5 without). Repeating that with the publisher's own confidence scores changed none of the missed counts. <Doc href="docs/SVMOT_LABEL_BOXES_PROTOCOL.md">Clean-box check</Doc>, <Doc href="docs/SVMOT_SCORES_PROTOCOL.md">scores check</Doc>.</p>
          <p><strong>Does it hold elsewhere?</strong> On 16 more SVMOT sequences from four other scenes, misses fell from 82 to 19. That counts as supporting evidence only, because SVMOT was chosen again knowing its first result. One check cut the other way: with a much smaller detector on the motorway videos, the gain shrank from six vehicles to one. The size of the effect depends on the detector.</p>
        </section>

        <section aria-labelledby="why" className="mt-16">
          <SectionHeading id="why" label="Why it happens">Shape change, and small fast vehicles</SectionHeading>
          <p>Replaying every refused link shows which part of the gate said no. On SVMOT, all 19 vehicles that switching the gate off recovered had been refused because their box <strong>changed shape</strong>: large vehicles close to the camera. The gate allows a fixed amount of shape change that is about a quarter of a walking person's width-to-height ratio but only a twentieth of a car's.</p>
          <Figure src="/assets/gate-miss-explanation.png" alt="Scatter plots of missed crossings by vehicle box height and speed on GRAM-RTM and SVMOT, coloured by the gate component that refused them" caption="Missed vehicles by size and speed. Orange: refused for shape change. Outlined points were recovered with the gate off." width={1500} height={600} />
          <p>A narrower fix that ignores shape helped, but never as much as switching the gate off. On the Urban1 street, the vehicles it still missed were small (a median of 36 pixels tall) and fast for their size, refused for sideways movement the gate does not expect from a small box. These explanations came after the tests, so they are likely reasons rather than proven ones. <Doc href="docs/GATE_MISS_EXPLANATION.md">Full replay</Doc>.</p>
        </section>

        <Callout label="What this does not show" negative>
          <ul className="list-disc space-y-2 pl-5">
            <li><strong>Busy junctions are untested.</strong> All views are elevated roads with mostly straight traffic. Turning traffic is where the gate may help, and no public junction dataset with complete labels and suitable terms was available.</li>
            <li><strong>One tracker family, mainly one detector.</strong> Both trackers are ByteTrack-style, and a smaller detector shrank the benefit.</li>
            <li><strong>Some SVMOT video had been seen before.</strong> Short clips from eight of its nine test sequences were opened for earlier checks, a week before its rules were written. In the frames after those clips, misses still fell from 16 to 1 of 74. <Doc href="docs/SVMOT_GATE_TEST_PROTOCOL.md#correction-2026-12-23">Correction and split result</Doc>.</li>
            <li><strong>Small tests, no error bars.</strong> Each test has 99 to 502 crossings. The consistency across datasets matters more than any single gap.</li>
            <li><strong>Pedestrians are unaffected, not helped.</strong> On MOT17 the change was negligible (HOTA 47.78 → 47.97).</li>
          </ul>
        </Callout>

        <section aria-labelledby="changes" className="mt-16">
          <SectionHeading id="changes" label="What changes">An opt-in preset, not a new default</SectionHeading>
          <p>Since VisionTrack 0.6.0, gate off is available as <code>preset("traffic")</code>. The library default keeps the gate on, because a default change was set to need one more independent test, and none has qualified so far. A short paper describing all of this is being prepared.</p>
          <pre className="my-8 overflow-x-auto rounded-2xl bg-[#07100e] p-6 font-mono text-xs leading-6 text-white/80"><code className="!border-0 !bg-transparent !p-0 !text-[inherit] !text-white/80"><span className="text-emerald-300">from</span> visiontrack <span className="text-emerald-300">import</span> ByteTracker, preset{`\n\n`}tracker = ByteTracker(preset(<span className="text-amber-200">"traffic"</span>))  <span className="text-white/40"># gate off, everything else default</span></code></pre>
          <p className="text-base leading-7 text-slate-500">Thanks to the teams behind <strong>GRAM-RTM</strong> (University of Alcalá), <strong>SVMOT</strong> and <strong>RoundaboutHD</strong> (University of Bath) for publishing their data. Datasets stay with their publishers; only code, counts and hashes are released here.</p>
          <div className="mt-10 flex flex-wrap gap-3">
            <Button asChild size="lg"><a href={`${repo}/docs/TRAFFIC_PRESET.md`}><FileText className="size-4" />Traffic preset and evidence</a></Button>
            <Button asChild size="lg" variant="outline"><a href="https://github.com/hulagerushikesh/visiontrack"><Github className="size-4" />Code on GitHub</a></Button>
            <Button asChild size="lg" variant="ghost"><a href="/writeup">The wider study <ArrowRight className="size-4" /></a></Button>
          </div>
        </section>
      </article>
    </div>
  </>
}
