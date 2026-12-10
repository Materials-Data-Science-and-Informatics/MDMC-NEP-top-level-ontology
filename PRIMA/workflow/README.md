# PRIMA Workflow module

This is the **3.0 development draft** of the shared workflow module discussed for the MBB–PRIMA alignment. Open the [HTML documentation](ver_3_0/index.html), the [WebVOWL view](ver_3_0/webvowl/index.html#prima-workflow), or the [Turtle ontology](ver_3_0/prima-workflow.ttl) for review. The namespace and version IRI are proposed; they have not been published.

The ontology imports PRIMA core using its declared ontology IRI, `https://purls.helmholtz-metadaten.de/prima/core`. The adjacent [XML catalog](ver_3_0/catalog-v001.xml) resolves that import to the local **3.0** core OWL file in catalog-aware editors such as Protégé. Core declares `owl:versionInfo "3.0"` but no `owl:versionIRI`, so the workflow uses the canonical ontology IRI rather than treating `core?version=3.0` as its declared identifier. The catalog retains the version-URL alias for compatibility. Core and PRIMA-complete have not acquired a workflow dependency. The workflow module imports no MBB ontology.

In Protégé, use **File → Open** to open `ver_3_0/prima-workflow.owl` with the catalog beside it. The Active ontology IRI should be `https://purls.helmholtz-metadaten.de/prima/workflow`, and **Direct Imports** should contain `https://purls.helmholtz-metadaten.de/prima/core`. The import closure should contain workflow and core, including core's Protocol and Study classes. After updating files externally, close the existing workflow window without saving its older in-memory copy, then reopen the file to load the updated import declaration.

## Classes and properties

Namespace: `https://purls.helmholtz-metadaten.de/prima/workflow#`, prefix `prima-workflow:`.

| Term | Meaning and foundation |
|---|---|
| `Schedule` | An IAO directive information entity prescribing intended timing and ordering of work. |
| `ScheduleEntry` | An IAO directive information entity grouping action specifications with intended timing. An entry may group several instructions. |
| `ScheduledActionSpecification` | An IAO action specification assigned to a schedule entry, prescribing an action for one intended occurrence. It is an instruction, not the performed action. |
| `hasScheduleEntry` | Schedule → schedule entry. A sub-property of BFO has part (`BFO_0000051`). |
| `hasScheduledAction` | Schedule entry → scheduled action specification. |
| `executesActionSpecification` | COB planned process → IAO action specification. The process attempts to carry out the instruction; completion and success are not entailed. |

These are the module's six native terms: three classes and three properties. Domain and range declarations infer types when a link is asserted; they do not require links or impose exactly-one cardinalities. A scheduled instruction can have no execution, and several attempts can refer to the same instruction. A process must have started to qualify as a planned process. Missing execution records alone do not establish that an instruction was never performed.

An ongoing whole test can contain a completed measurement through BFO has occurrent part (`BFO_0000117`). It is not thereby completed or a PRIMA Study. PRIMA's existing `executesProtocol` has a completed-process domain and Protocol range; `executesActionSpecification` does not inherit from it. `hasScheduledAction` does not inherit from RO has characteristic (`RO_0000053`), whose specifically dependent continuant range is unsuitable for information specifications.

Schedule membership is stated with `hasScheduleEntry`. Timestamps and status vocabularies remain the responsibility of consuming models. In current MBB examples, schedule → `experiment:entries` → entry and schedule/layout → `immersion:hasTest` → test plan retain their directions. Contextual replacements for entry → planned action and activity → planned action are not global equivalent-property assertions. No MBB class mapping has been applied by this module.

## Selected external axioms

PRIMA core locally declares its reused external terms. This module follows that approach and adds a **selected excerpt**, rather than importing the full IAO ontology:

- IAO action specification (`IAO_0000007`) and objective specification (`IAO_0000005`): declarations, labels, definitions and their directive-information parent.
- IAO plan specification (`IAO_0000104`): the two `has part some` restrictions requiring action-specification and objective-specification parts. PRIMA Protocol inherits these requirements in the workflow import closure. They do not require explicit RDF values under OWL's open-world semantics or establish procedural completeness.
- BFO continuant/occurrent and specifically dependent/generically dependent continuant disjointness: these make the category distinctions explicit in this closure.

The selected axioms are attributed individually to [IAO version 2026-03-30](http://purl.obolibrary.org/obo/iao/2026-03-30/iao.owl). Imported term annotations and these axioms retain their upstream attribution and [CC BY 4.0 licence](https://creativecommons.org/licenses/by/4.0/). The retrieved [IAO source](https://raw.githubusercontent.com/information-artifact-ontology/IAO/master/iao.owl) had SHA-256 `c27ff2964a2ad8165bc365698b628aae95108411384aa4450e6e1b1e82bf0f41`. This is not a complete IAO/BFO import closure. Core's own declarations and its source files are unchanged.

The proposed MBB Protocol alignment still requires revised definitions and ancestry, plus reproducible instructions, objectives, parameters, layout and timing. An SOP reference alone is insufficient. The module does not turn existing MBB records into qualifying Protocols.

## Regenerate the documentation

Run from the repository root with the project environment available:

```bash
uv run python monitor_utils/regenerate_serializations.py workflow_v3 --vowl
```

The existing generator reads **`prima-workflow.owl`** and generates Turtle, JSON-LD, pyLODE HTML and OWL2VOWL JSON. If editing Turtle, synchronize the OWL file first to avoid overwriting newer changes:

```bash
uv run python -c 'from rdflib import Graph; Graph().parse("PRIMA/workflow/ver_3_0/prima-workflow.ttl").serialize(destination="PRIMA/workflow/ver_3_0/prima-workflow.owl", format="xml")'
```

OWL2VOWL requires Java and the repository's Coursier launcher (`monitor_utils/cs`). PRIMA versioned imports are resolved from local OWL files during generation. The JSON copies at `prima-workflow.owl.json` and `webvowl/data/prima-workflow.json` must match. The viewer uses the existing PRIMA static assets. If those assets need setting up again:

```bash
uv run python monitor_utils/update_webvowl_json.py PRIMA/workflow/ver_3_0/prima-workflow.owl.json --module workflow --ontology-id prima-workflow --ontology-name 'PRIMA Workflow (3.0 development draft)'
```

To review the pages locally:

```bash
uv run python -m http.server 8766 --bind 127.0.0.1
```

Open [the HTML page](http://127.0.0.1:8766/PRIMA/workflow/ver_3_0/index.html) or [WebVOWL](http://127.0.0.1:8766/PRIMA/workflow/ver_3_0/webvowl/index.html#prima-workflow). The graph shows schema relationships; it is not a chronology of laboratory work. Imported core concepts remain in the graph. The workflow viewer disables automatic degree-based collapsing at startup so all three native classes stay visible. Use Search to locate a term and the zoom/centre controls to inspect its connections.

Generation tools used for this draft: RDFLib 7.4.0, pyLODE 3.2.1 and OWL2VOWL 0.3.1. The generator pins the OWL2VOWL Maven coordinate; the project dependency versions are recorded in `uv.lock`.

## Checks

```bash
uv run python -m unittest discover -s monitor_utils -p 'test_workflow.py' -v
```

The checks cover serialization agreement, local import resolution, visualization correspondence and generation failures. When Java and `monitor_utils/tools/robot.jar` are available, HermiT also checks the local core/workflow/experiment closure with repeated attempts, an instruction without an execution, and a completed measurement within an overall run. Negative cases check the required action/objective parts and incompatible process/information categories. The characteristic-link case explicitly supplies RO's upstream range axiom, which is absent from the current core excerpt. ROBOT is not bundled; see its [installation instructions](https://robot.obolibrary.org/).

These are ontology and documentation checks. Domain-specific SHACL forms and corrosion-rate queries remain outside this module. In particular, scheduled offsets must remain distinguishable from actual exposure timing when those queries are migrated.
