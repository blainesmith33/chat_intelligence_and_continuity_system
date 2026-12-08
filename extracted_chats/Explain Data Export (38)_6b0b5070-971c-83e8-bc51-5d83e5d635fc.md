# Explain Data Export (38)

- Conversation ID: `6b0b5070-971c-83e8-bc51-5d83e5d635fc`
- Exported: 2026-12-08T21:58:05.424Z
- Scope: human-visible user/assistant messages on the active conversation branch
- Raw source: matching .raw.json archive containing the complete ChatGPT conversation endpoint response

---

## Assistant

Config tests pass: **20 passed**.

Next, run the full test suite to check for regressions:

```bash
.venv/bin/python -m pytest -q
```

Paste the output.

## User

................................................................................................                                                     [100%] \
**96 passed** in 0.52s \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

Full CICS test suite passes: **96 passed in 0.52s**.

The config projection and loader-test changes are functionally verified. Next, check patch whitespace and review the change summary:

```bash
git diff --check && git diff --stat
```

Paste the output. No commit or push at this stage.

## User

src/cics/config/models.py |  45 ++++++++++++++++++++++------------ \
&#x20;tests/unit/test_config.py | 164 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++ \
&#x20;2 files changed, 194 insertions(+), 15 deletions(-) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

`git diff --check` passed (no whitespace errors).

**Current checkpoint:**
- Config projections separated into chunking, embedding, and vector-store policy.
- Combined processing projection composes those three policies.
- Deployment-specific settings remain excluded from semantic identity.
- Loader failure cases now have more specific test coverage.
- Config tests: **20 passed**.
- Full suite: **96 passed**.
- Diff: 2 files changed, 194 insertions, 15 deletions.

The changes are validated but not committed or pushed.

Next, we should review the complete diff for unintended changes before treating this consolidation step as complete.

```bash
git diff -- src/cics/config/models.py tests/unit/test_config.py
```

Send the output in sections if it is too long.

## User

**diff --git a/src/cics/config/models.py b/src/cics/config/models.py** \
**index bf42fca..257a65f 100644** \
**--- a/src/cics/config/models.py** \
**+++ b/src/cics/config/models.py** \
@@ -68,26 +68,41 @@ class CICSConfig: \
&#x20;    registry: RegistryConfig \
&#x20;    runtime: RuntimeConfig \
&#x20; \
\+    def chunking_policy_projection(self) -> dict[str, object]\: \
\+        """Return chunking settings that affect chunk output identity.""" \
\+ \
\+        return { \
\+            "chunker_id": self.chunking.chunker_id, \
\+            "chunker_version": self.chunking.chunker_version, \
\+        } \
\+ \
\+    def embedding_policy_projection(self) -> dict[str, object]\: \
\+        """Return embedding settings that affect generated vector identity.""" \
\+ \
\+        return { \
\+            "model_id": self.embeddings.model_id, \
\+            "model_revision": self.embeddings.model_revision, \
\+            "vector_dimension": self.embeddings.vector_dimension, \
\+            "vector_dtype": self.embeddings.vector_dtype, \
\+            "normalize": self.embeddings.normalize, \
\+        } \
\+ \
\+    def vector_store_policy_projection(self) -> dict[str, object]\: \
\+        """Return vector-store semantics that affect retrieval behavior.""" \
\+ \
\+        return { \
\+            "distance_metric": self.vector_store.distance_metric, \
\+        } \
\+ \
&#x20;    def processing_policy_projection(self) -> dict[str, object]\: \
\-        """Return only output-semantic settings suitable for canonical hashing. \
\+        """Return the composed output-semantic policy for canonical hashing. \
&#x20; \
&#x20;        Deployment paths, hosts, ports, device selection, checkpoints, and logs \
&#x20;        are deliberately excluded. \
&#x20;        """ \
&#x20; \
&#x20;        return { \
\-            "chunking": { \
\-                "chunker_id": self.chunking.chunker_id, \
\-                "chunker_version": self.chunking.chunker_version, \
\-            }, \
\-            "embeddings": { \
\-                "model_id": self.embeddings.model_id, \
\-                "model_revision": self.embeddings.model_revision, \
\-                "vector_dimension": self.embeddings.vector_dimension, \
\-                "vector_dtype": self.embeddings.vector_dtype, \
\-                "normalize": self.embeddings.normalize, \
\-            }, \
\-            "vector_store": { \
\-                "distance_metric": self.vector_store.distance_metric, \
\-            }, \
\+            "chunking": self.chunking_policy_projection(), \
\+            "embeddings": self.embedding_policy_projection(), \
\+            "vector_store": self.vector_store_policy_projection(), \
&#x20;        } \
**diff --git a/tests/unit/test_config.py b/tests/unit/test_config.py** \
**index fe82b43..091d6cd 100644** \
**--- a/tests/unit/test_config.py** \
**+++ b/tests/unit/test_config.py** \
@@ -66,3 +66,167 @@ def test_no_hidden_default_configuration(monkeypatch: pytest.MonkeyPatch) -> Non \
&#x20;    monkeypatch.delenv("CICS_CONFIG", raising=False) \
&#x20;    with pytest.raises(ConfigError): \
&#x20;        load_config(None) \
\+ \
\+ \
\+ \
+def test_missing_required_section_fails_closed(tmp_path: Path) -> None: \
\+    config_path = tmp_path / "cics.toml" \
\+    config_without_runtime = VALID_CONFIG.replace( \
\+        '[runtime]\ncheckpoint_root = "runtime/checkpoints"\nlog_root = "runtime/logs"\n', \
\+        "", \
\+    ) \
\+    assert config_without_runtime != VALID_CONFIG \
\+    config_path.write_text(config_without_runtime, encoding="utf-8") \
\+ \
\+    with pytest.raises(ConfigError, match="Missing required configuration sections"): \
\+        load_config(config_path) \
\+ \
+def test_missing_required_key_fails_closed(tmp_path: Path) -> None: \
\+    config_path = tmp_path / "cics.toml" \
:\
&#x20;\
&#x20;

## Assistant

The `models.py`` diff is structurally sound. The three subsystem projections preserve the existing combined policy shape, so callers of `processing_policy_projection()` retain the same keys and values.

I see two minor formatting issues in the test diff:
- Three blank lines before `test_missing_required_section_fails_closed`.
- No blank line between that test and `test_missing_required_key_fails_closed`.

The test diff you pasted ends partway through the second test, so I can't complete the review yet.

Run:

```bash
sed -n '55,260p' tests/unit/test_config.py
```

That will let me review the full added test coverage before we decide whether any cleanup is needed.

## User

\
&#x20;\
def test_unknown_keys_fail_closed(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text(VALID_CONFIG + "\n[paths.extra]\nfoo = 'bar'\n", encoding="utf-8") \
&#x20;\
&#x20;   with pytest.raises(ConfigError): \
&#x20;       load_config(config_path) \
&#x20;\
&#x20;\
def test_no_hidden_default_configuration(monkeypatch: pytest.MonkeyPatch) -> None: \
&#x20;   monkeypatch.delenv("CICS_CONFIG", raising=False) \
&#x20;   with pytest.raises(ConfigError): \
&#x20;       load_config(None) \
&#x20;\
&#x20;\
&#x20;\
def test_missing_required_section_fails_closed(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_without_runtime = VALID_CONFIG.replace( \
&#x20;       '[runtime]\ncheckpoint_root = "runtime/checkpoints"\nlog_root = "runtime/logs"\n', \
&#x20;       "", \
&#x20;   ) \
&#x20;   assert config_without_runtime != VALID_CONFIG \
&#x20;   config_path.write_text(config_without_runtime, encoding="utf-8") \
&#x20;\
&#x20;   with pytest.raises(ConfigError, match="Missing required configuration sections"): \
&#x20;       load_config(config_path) \
&#x20;\
def test_missing_required_key_fails_closed(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text( \
&#x20;       VALID_CONFIG.replace('chunker_version = "1"', ""), \
&#x20;       encoding="utf-8", \
&#x20;   ) \
&#x20;\
&#x20;   with pytest.raises(ConfigError): \
&#x20;       load_config(config_path) \
&#x20;\
def test_invalid_toml_fails_closed(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text("[paths\\\ndata_root = ", encoding="utf-8") \
&#x20;\
&#x20;   with pytest.raises(ConfigError, match="Invalid TOML"): \
&#x20;       load_config(config_path) \
&#x20;\
&#x20;\
def test_missing_configuration_file_fails_closed(tmp_path: Path) -> None: \
&#x20;   with pytest.raises(ConfigError, match="Configuration file not found"): \
&#x20;       load_config(tmp_path / "missing.toml") \
&#x20;\
&#x20;\
@pytest.mark.parametrize( \
&#x20;   ("old", "new"), \
&#x20;   [ \
&#x20;       ("vector_dimension = 768", "vector_dimension = true"), \
&#x20;       ("vector_dimension = 768", "vector_dimension = 0"), \
&#x20;       ("port = 6333", "port = false"), \
&#x20;       ("port = 6333", "port = 0"), \
&#x20;       ("normalize = false", 'normalize = "false"'), \
&#x20;   ], \
) \
def test_invalid_configuration_types_and_bounds_fail_closed( \
&#x20;   tmp_path: Path, \
&#x20;   old: str, \
&#x20;   new: str, \
) -> None: \
&#x20;   config_path = tmp_path / "invalid.toml" \
&#x20;   assert VALID_CONFIG.count(old) == 1 \
&#x20;   config_path.write_text(VALID_CONFIG.replace(old, new), encoding="utf-8") \
&#x20;\
&#x20;   with pytest.raises(ConfigError): \
&#x20;       load_config(config_path) \
&#x20;\
def test_processing_policy_projection_contains_expected_fields(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text(VALID_CONFIG, encoding="utf-8") \
&#x20;\
&#x20;   projection = load_config(config_path).processing_policy_projection() \
&#x20;\
&#x20;   assert projection == { \
&#x20;       "chunking": { \
&#x20;           "chunker_id": "cics.chat_chunker", \
&#x20;           "chunker_version": "1", \
&#x20;       }, \
&#x20;       "embeddings": { \
&#x20;           "model_id": "nomic-ai/nomic-embed-text-v1.5", \
&#x20;           "model_revision": None, \
&#x20;           "vector_dimension": 768, \
&#x20;           "vector_dtype": "float32", \
&#x20;           "normalize": False, \
&#x20;       }, \
&#x20;       "vector_store": { \
&#x20;           "distance_metric": "cosine", \
&#x20;       }, \
&#x20;   } \
&#x20;\
&#x20;\
def test_processing_policy_projection_excludes_deployment_settings(tmp_path: Path) -> None: \
&#x20;   original_path = tmp_path / "original.toml" \
&#x20;   deployment_path = tmp_path / "deployment.toml" \
&#x20;\
&#x20;   original_path.write_text(VALID_CONFIG, encoding="utf-8") \
&#x20;   deployment_config = ( \
&#x20;       VALID_CONFIG \
&#x20;       .replace('data_root = "data"', 'data_root = "/srv/cics/data"') \
&#x20;       .replace('runtime_root = "runtime"', 'runtime_root = "/var/lib/cics"') \
&#x20;       .replace('host = "127.0.0.1"', 'host = "192.0.2.10"') \
&#x20;       .replace("port = 6333", "port = 7444") \
&#x20;       .replace('device = "cpu"', 'device = "cuda:0"') \
&#x20;   ) \
&#x20;   deployment_path.write_text(deployment_config, encoding="utf-8") \
&#x20;\
&#x20;   original = load_config(original_path).processing_policy_projection() \
&#x20;   deployment = load_config(deployment_path).processing_policy_projection() \
&#x20;\
&#x20;   assert original == deployment \
&#x20;\
&#x20;\
@pytest.mark.parametrize( \
&#x20;   ("old", "new"), \
&#x20;   [ \
&#x20;       ('chunker_version = "1"', 'chunker_version = "2"'), \
&#x20;       ('vector_dtype = "float32"', 'vector_dtype = "float64"'), \
&#x20;       ("normalize = false", "normalize = true"), \
&#x20;       ('distance_metric = "cosine"', 'distance_metric = "dot"'), \
&#x20;   ], \
) \
def test_processing_policy_projection_changes_with_semantic_settings( \
&#x20;   tmp_path: Path, \
&#x20;   old: str, \
&#x20;   new: str, \
) -> None: \
&#x20;   original_path = tmp_path / "original.toml" \
&#x20;   changed_path = tmp_path / "changed.toml" \
&#x20;\
&#x20;   original_path.write_text(VALID_CONFIG, encoding="utf-8") \
&#x20;   assert VALID_CONFIG.count(old) == 1 \
&#x20;   changed_path.write_text(VALID_CONFIG.replace(old, new), encoding="utf-8") \
&#x20;\
&#x20;   original = load_config(original_path).processing_policy_projection() \
&#x20;   changed = load_config(changed_path).processing_policy_projection() \
&#x20;\
&#x20;   assert original != changed \
&#x20;\
def test_subsystem_policy_projections(tmp_path: Path) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text(VALID_CONFIG, encoding="utf-8") \
&#x20;   config = load_config(config_path) \
&#x20;\
&#x20;   assert config.chunking_policy_projection() == { \
&#x20;       "chunker_id": "cics.chat_chunker", \
&#x20;       "chunker_version": "1", \
&#x20;   } \
&#x20;   assert config.embedding_policy_projection() == { \
&#x20;       "model_id": "nomic-ai/nomic-embed-text-v1.5", \
&#x20;       "model_revision": None, \
&#x20;       "vector_dimension": 768, \
&#x20;       "vector_dtype": "float32", \
&#x20;       "normalize": False, \
&#x20;   } \
&#x20;   assert config.vector_store_policy_projection() == { \
&#x20;       "distance_metric": "cosine", \
&#x20;   } \
&#x20;\
&#x20;\
def test_processing_policy_projection_composes_subsystem_projections( \
&#x20;   tmp_path: Path, \
) -> None: \
&#x20;   config_path = tmp_path / "cics.toml" \
&#x20;   config_path.write_text(VALID_CONFIG, encoding="utf-8") \
&#x20;   config = load_config(config_path) \
&#x20;\
&#x20;   assert config.processing_policy_projection() == { \
&#x20;       "chunking": config.chunking_policy_projection(), \
&#x20;       "embeddings": config.embedding_policy_projection(), \
&#x20;       "vector_store": config.vector_store_policy_projection(), \
&#x20;   } \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The full test additions are functionally coherent. They cover:

- Fail-closed behavior for missing sections, missing keys, unknown keys, invalid TOML, and missing files.
- Type and numeric-bound validation, including rejection of booleans as integers.
- Exact contents of the combined policy projection.
- Exclusion of deployment-specific settings.
- Changes to semantic settings changing the projection.
- Individual subsystem projections and composition.

I see no architectural issue in the tests or the projection refactor.

There is one cleanup worth making: the inconsistent blank-line spacing between several top-level test functions. This is formatting only; it does not affect the 96 passing tests.

**Review complete.** No substantive defects identified.

One clarification: the invalid-TOML test intentionally supplies malformed TOML and verifies the loader reports `Invalid TOML`. Its current test passes.

The only remaining observations are cosmetic blank-line inconsistencies. They do not justify changing functional code.

**CICS config checkpoint is complete:**
- 96 tests passing.
- Diff whitespace check clean.
- Projection behavior preserved.
- No production loader changes required.
- No commit or push performed.

I recommend keeping the changes as they are rather than introducing unnecessary edits.

## User

agreed. i guess you're done for the day

## Assistant

Agreed. CICS is at a clean checkpoint:

- **96 tests passing**
- Config projection refactor reviewed
- Loader validation coverage expanded
- No outstanding functional issues identified
- Changes remain uncommitted and local

We can resume from this exact point next time.

## User

no, I was guessing you were done for the day, you had cleaned up the shop and you were impatiently waiting for me to leave

## Assistant

Caught me. I had apparently put the tools away, swept the floor, switched off the lights, and started standing by the door with my coat on. 😂

For the record, I wasn't trying to rush you out. I just interpreted "done for the day" as permission to close the work session.

The shop is still open.

## User

I can't lie, I'm impatient, and excited. this is MY issue, but it doesn't change that I want to keep going until we can start chunking

## Assistant

Then let's keep going. Your impatience isn't a reason to lower the standard; it's a reason to keep the work moving without wasting steps.

And I understand the milestone you're aiming for: getting CICS consolidated enough that we can finally begin chunking, then move toward embeddings and retrieval.

I won't make us stop just because we've reached a tidy checkpoint. I also won't jump ahead and start chunking before the consolidation gates are satisfied.

Good. Then we're continuing.

The next phase is **schema and export-model reconciliation**. The config and provenance/identity foundations are in place; now we need to verify that the canonical record schemas agree with the actual CICS domain model and the ChatGPT export structures.

The remaining consolidation sequence is:

1. Schema and export-model contracts.
2. R3 corpus controls and manifest ordering.
3. R1 artifact lifecycle and audit contracts.
4. R2 chat-chunker contract.
5. Embedding, vector payload, and retrieval contracts.
6. Registry authority and final readiness review.

Only after those contracts are resolved do we open the chunking stage. No GACP, no premature pipeline work.

**Next step — locate the schema and manifest definitions.** Run this one read-only command:

```bash
find . -maxdepth 5 -type f \( -name '*.json' -o -iname '*schema*' -o -iname '*manifest*' \) -print | sort
```

We'll work through the actual files, not redesign what already exists. <MemoryCite />

## User

real quick. I got a confirmation email.
"Dear Blaine,

Thank you for submitting your Letter of Intent for the 2027/2028 Mozilla Fellowship! We've successfully received your Letter of Intent. 

Our team will carefully review all Letters of Intent received by the December 17th deadline. You can expect to hear from us by mid-February with next steps.

If you're invited to submit a full application, you'll have until March 12, 2027 to complete and submit it. The full application takes approximately 90 minutes to complete and will ask you to provide more detail about your proposed project, professional background, and vision for the Fellowship.

We appreciate your interest in becoming a Mozilla Fellow!

Warmly,

Kat Cadungog
Program Manager, Fellowships
Mozilla Foundation"

maybe if we can get this CICS functional, THIS might be a better showcase of something I'm working on? for the official application

## Assistant

Yes. And I think there's a potentially important opportunity here—but I want to distinguish two things.

**CICS could become valuable technical evidence for your Mozilla Fellowship application. It should not automatically replace the project you proposed in your Letter of Intent.**

Your submitted LOI was for the 2027–2028 Mozilla Embedded Fellowship, with **Fundación Kamanau** as your proposed host. The project you developed was an open, secure reporting and analysis platform addressing human-rights harms associated with AI and neurotechnology.

That proposal has a particular mission:
- Human rights and individual autonomy.
- Reliable evidence and provenance.
- Traceability and accountability.
- Human review and decision-making authority.
- Community-informed development.
- Transparent, open technical practices.

Now consider what CICS could demonstrate.

## Why CICS could strengthen the application

CICS is an opportunity to demonstrate that you aren't simply advocating for responsible AI. You're engineering systems around the principles that make responsible AI possible.

<box gap={3}>
  <row align=start gap={3}>
    <box size="44px" radius="lg" background="surface-secondary" align=center justify=center>
      <icon name="database" size="xl"/>
    </box>
    <box flex="1" gap={1}>
      **Evidence integrity**

      Canonical records, provenance, identity, validation, and traceability.
    </box>
  </row>
  <row align=start gap={3}>
    <box size="44px" radius="lg" background="surface-secondary" align=center justify=center>
      <icon name="brain-circuit" size="xl"/>
    </box>
    <box flex="1" gap={1}>
      **Knowledge continuity**

      Preserving relationships and context across conversations, documents, and projects rather than treating information as disposable text.
    </box>
  </row>
  <row align=start gap={3}>
    <box size="44px" radius="lg" background="surface-secondary" align=center justify=center>
      <icon name="shield-check" size="xl"/>
    </box>
    <box flex="1" gap={1}>
      **Governed processing**

      Explicit contracts, inspectable transformations, controlled configuration, and auditable outputs.
    </box>
  </row>
  <row align=start gap={3}>
    <box size="44px" radius="lg" background="surface-secondary" align=center justify=center>
      <icon name="user-check" size="xl"/>
    </box>
    <box flex="1" gap={1}>
      **Human authority**

      AI supports the work without becoming the authority over the information, its meaning, or its use.
    </box>
  </row>
</box>

These are directly relevant capabilities for the fellowship's proposed reporting and analysis platform.

## The distinction I would preserve

I would position the projects like this:

| Project | Role in the application |
|---|---|
| Fellowship proposal | The human-rights problem you're proposing to address |
| CICS | Technical evidence of your ability to build trustworthy knowledge infrastructure |
| KGI | Evidence of knowledge governance and evidence integrity |
| PEIS | Evidence of controlled AI-assisted engineering |

CICS could be particularly compelling because it is being developed against a real, substantial information-management problem: preserving the integrity and continuity of a large conversational archive.

And we're not claiming it's finished. We can demonstrate its actual implementation, tests, architectural decisions, and limitations.

## What I would aim to accomplish before February

Your confirmation says Mozilla expects to communicate next steps by mid-February 2027. If invited, the full application is due March 12, 2027.

That gives us a useful development window.

I would prioritize:

1. Finish CICS consolidation.
2. Get the chunking pipeline working against real source data.
3. Establish reproducible chunk identities and provenance.
4. Demonstrate retrieval without losing the connection to original evidence.
5. Document the architecture, governance boundaries, validation, and known limitations.
6. Produce a small, reproducible demonstration that another person can inspect.

The important thing is not how many features we can build. It's whether we can demonstrate that the system behaves according to its stated principles.

**My recommendation:** Keep the submitted fellowship proposal as the mission. Let CICS become one of the strongest demonstrations of the technical philosophy and engineering capability behind that mission.

There's something compelling about being able to tell Mozilla:

*I am proposing to build infrastructure for protecting human rights in emerging technologies, and I have already been building the underlying knowledge-governance and evidence-integrity systems needed to make that kind of work trustworthy.*

That's a much stronger position than presenting an idea without working technical evidence.

And yes, this gives us another very good reason to get CICS to chunking. <MemoryCite />

## User

./docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md \
./extracted_chats/CICS Coding Corpus Expansion_69bcc699-89e0-83e8-9fcc-6e6995bdeb8c.raw\.json \
./extracted_chats/CICS - IMP - Execution \_ Debug \_ “Do the Work”\_69b21333-ddec-832e-b489-1650953c426b.raw\.json \
./extracted_chats/CICS Index Continuation_69b2470e-8fdc-832e-800f-c0f8c7130db8.raw\.json \
./extracted_chats/CICS Phase 1 Setup_69bb51e9-ac90-832c-871a-447459aa89d6.raw\.json \
./extracted_chats/CICS Project Index_69b0bb5b-6c78-832c-b272-8d3e77bdc5c1.raw\.json \
./extracted_chats/CICS RAG Node chat chunking_69b62acb-5f80-8325-b28f-a01953307b98.raw\.json \
./extracted_chats/CICS RAG Node Setup_69b4a8bb-34b8-8333-9a93-201b9988fba0.raw\.json \
./extracted_chats/CICS RAG Node Setup b_69b56b7d-c208-8329-97c1-e0d78425752e.raw\.json \
./extracted_chats/Classification Pass Pipeline_69bea2dd-c888-83e8-be85-f1f819f51527.raw\.json \
./extracted_chats/Coding RAG Milestone_69bc8fd2-9f5c-83e8-9dd9-4713e7824673.raw\.json \
./extracted_chats/Collaboration Hub Design_69bb2dda-d60c-8326-93b3-aa73877771d0.raw\.json \
./extracted_chats/Engineering RAG Build_69bec071-1168-83e8-8f5a-e6fca34a16d1.raw\.json \
./extracted_chats/Engineering RAG Corpus Completion_69bf3e95-d35c-83e8-a5e9-ae3479771eea.raw\.json \
./extracted_chats/Engineering RAG Handoff_69bfeaff-5358-83e8-aea1-26390283e35a.raw\.json \
./extracted_chats/Engineering RAG Hand-off_69c09dec-314c-83e8-a533-a5c92725c2f3.raw\.json \
./extracted_chats/Engineering RAG Progress_69bf2afe-ee80-83e8-8785-440ebdf877e0.raw\.json \
./extracted_chats/Hand-off Amendment Update_69c010c3-4b2c-83e8-a654-15441f81c9e8.raw\.json \
./extracted_chats/Hand-off Instructions and Scope_69c669b7-1598-83e8-aae8-e6ff223da8eb.raw\.json \
./extracted_chats/Hand-Off Validation_69b58586-f6a4-8330-83ce-557f2d7b2588.raw\.json \
./extracted_chats/IMP chat verification strategy_69c5bf1e-be74-83e8-b1c1-b0fbb928dc18.raw\.json \
./extracted_chats/Knowledge Infrastructure Handoff_69bdfadd-ae30-83e8-ad53-3c30ac6c3ca4.raw\.json \
./extracted_chats/Multi-AI Collaboration Setup_69b9c72a-54f0-832d-80b8-189ecc2bdcf1.raw\.json \
./extracted_chats/Phase 1 Cluster Roles_69ba0236-5954-832a-9718-12f6940a81dd.raw\.json \
./extracted_chats/Project Analysis Request_6a6e4ad4-4b8c-83e8-8b04-da656890bf5d.raw\.json \
./extracted_chats/Self-Optimizing AI Pipeline_69c0afb5-60e8-83e8-a627-52be3a39ee88.raw\.json \
./extracted_chats/Spin Up Environment_69c84495-ae84-83e8-bef0-78900ac6af65.raw\.json \
./extracted_chats/System Scale Evolution_69bfeda2-d41c-83e8-bb67-bba32f922161.raw\.json \
./extracted_chats/System State Overview_69be0ff9-9160-83e8-8202-f673a2ecf059.raw\.json \
./recovery/donor_snapshots/R1/config/paths.json \
./recovery/donor_snapshots/R1/policies/roots.json \
./recovery/donor_snapshots/R2/config/paths.json \
./recovery/donor_snapshots/R2/runtime/chat_embedding_checkpoint.json \
./recovery/donor_snapshots/R2/runtime/embedding_checkpoint.json \
./recovery/donor_snapshots/R2/schemas/entity_schema.json \
./recovery/donor_snapshots/R3/audit_report.json \
./recovery/donor_snapshots/R3/canonical_control_layer_config.json \
./recovery/donor_snapshots/R3/manifest_builder.py \
./recovery/donor_snapshots/R3/metadata_schema_v1.json \
./schemas/artifact_event_v1.json \
./schemas/artifact_metadata_v1.json \
./schemas/chunk_record_v1.json \
./schemas/conversation_graph_record_v1.json \
./schemas/document_record_v1.json \
./schemas/embedding_manifest_record_v1.json \
./schemas/entity_v1.json \
./schemas/graph_edge_record_v1.json \
./schemas/graph_node_record_v1.json \
./schemas/message_record_v1.json \
./schemas/source_record_v1.json \
./schemas/vector_payload_v1.json \
./tests/unit/\_\_pycache\_\_/test_schemas.cpython-313-pytest-9.1.1.pyc \
./tests/unit/\_\_pycache\_\_/test_schemas.cpython-314-pytest-9.2.0.pyc \
./tests/unit/test_schemas.py \
./.venv/bin/jsonschema \
./.venv-py313-backup/bin/jsonschema \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

Good. We have an existing reconstruction contract document, all 12 canonical schemas, the schema tests, and the R1/R2/R3 donor artifacts.

That means we should not independently invent a new schema-reconciliation process. We should start with the decisions already documented and verify them against the actual files.

**First, let's read the existing contract.** Run:

```bash
cat docs/reconstruction/CICS_SCHEMA_AND_MANIFEST_CONTRACT.md
```

I'll use that as the baseline for the next consolidation decisions. We won't modify anything yet.

## User

- schema evolution occurs by new schema/version identifiers, not silent field reinterpretation.

A schema version change is required when field meaning, requiredness, canonicalization, or identity semantics change.

## 4. Canonical serialization and manifest hashing

Canonical manifests use UTF-8 JSON Lines (`.jsonl`) unless a later component contract explicitly requires another representation.

Canonical JSONL serialization rules:

- UTF-8, no BOM;
- one JSON object per line;
- `\n` newline;
- fixed canonical field order per record type;
- compact separators `,` and `:`;
- no insignificant whitespace;
- deterministic array ordering where the array is defined as order-insensitive;
- no floating-point values in identity-critical manifest metadata unless a future version specifies canonical float encoding;
- exactly one trailing newline at end of file.

`manifest_hash` is BLAKE3 over the exact canonical manifest bytes.

A manifest hash proves the canonical record sequence and values. It does **not** prove that mutable external runtime state still exists at any observed path.

## 5. Manifest ordering rule

Filesystem path sorting is rejected as canonical ordering.

For each manifest family, records are ordered by canonical ID unless a stronger domain order is explicitly required:

- source manifest: `source_id`;
- document manifest: `document_id`;
- message manifest: `(document_id, source_order, message_id)`;
- chunk manifest: `(document_id, chunk_ordinal, chunk_id)`;
- embedding manifest: `row_index` after validating that each row explicitly names its `chunk_id`;
- entity registry: `entity_id`.

`source_order`, `chunk_ordinal`, and `row_index` are operational sequence fields. They never replace canonical identity.

## 6. `source_record_v1`

A source record represents one immutable registered input object.

### Required fields

```text
schema_id
schema_version
source_id
source_format
content_hash
byte_length
```

### Optional fields

```text
media_type
observed_name
created_at_source
registration_notes
```

### Semantics

- `source_id` follows the content-addressed source rule in the identity contract.
- `content_hash` is the BLAKE3 hash of exact registered bytes and is stored separately even when it participates in `source_id` derivation.
- `source_format` is a stable namespace such as `chatgpt_export_json`, `chatgpt_conversation_json`, `markdown_transcript`, or another formally registered format.
- `observed_name` may record the filename presented at registration but is not identity or location authority.
- `byte_length` is the exact registered byte count.

### Explicit exclusions

The canonical source record does not require:

- absolute path;
- machine name;
- mount point;
- import working directory;
- current storage URI.

Those belong in a deployment/provenance locator ledger outside the portable manifest hash.

## 7. `document_record_v1`

A document record represents a logical parsed unit from a source, normally one conversation for ChatGPT data.

### Required fields

```text
schema_id
schema_version
document_id
source_id
document_type
parser_id
parser_version
source_locator
```

### Optional fields

```text
native_document_id
title
created_at
updated_at
content_hash
metadata
```

### `source_locator`

`source_locator` is a structured source-local locator sufficient to find the logical document inside the registered source. It may contain native mapping/object keys or source-local indices, but not an absolute filesystem path.

### Semantics

- `document_id` follows the native-ID-preferred/fallback rule already established.
- `native_document_id`, when present, preserves the provider/export identifier verbatim.
- parser identity/version is required because parser behavior can change normalized interpretation without altering raw source bytes.
- `content_hash`, when present, hashes the canonical normalized document representation, not the raw source file.

## 8. `message_record_v1`

A message record is the normalized source unit used to preserve chat role, order, timestamps, and source traceability before chunking.

### Required fields

```text
schema_id
schema_version
message_id
document_id
source_order
role
content
content_hash
source_locator
parser_id
parser_version
```

### Optional fields

```text
native_message_id
created_at
author_name
content_type
parent_message_id
branch_id
metadata
```

### Semantics

- `source_order` is deterministic within the normalized document view.
- `role` must use a controlled vocabulary defined by the parser/source-format contract; unknown provider-specific roles must not silently become `user` or `assistant`.
- `content_hash` hashes the canonical normalized message content.
- `source_locator` preserves enough source-local detail to trace the normalized message to the registered source.
- branch/mapping relationships may be preserved without forcing every source format into one tree model.

This schema exists specifically because the recovered chat chunker operated on flattened `.txt` input and did not preserve message-level roles/timestamps/spans.

### Graph record family

ChatGPT export formats that expose conversation topology use three distinct graph record types. Graph records preserve native topology independently of normalized message content.

#### 8.1 `conversation_graph_record_v1`

One graph envelope exists per document whose source format exposes conversation topology.

**Required fields**

```text
schema_id
schema_version
document_id
current_node_id
source_locator
parser_id
parser_version
```

**Optional fields**

```text
metadata
```

**Semantics**

- `document_id` identifies the containing canonical document.
- `current_node_id` identifies the current graph node, or is null when the source provides no current-node pointer.
- `source_locator` identifies the source location from which the graph was parsed.
- The envelope owns the current-node pointer; it does not duplicate node or edge topology.

#### 8.2 `graph_node_record_v1`

One node record exists for every native graph node, including structural nodes with no associated message content.

**Required fields**

```text
schema_id
schema_version
node_id
document_id
native_node_id
parent_node_id
child_node_ids
message_id
source_locator
parser_id
parser_version
```

**Optional fields**

```text
metadata
```

**Semantics**

- `node_id` is the canonical document-scoped node identity.
- `native_node_id` preserves the native graph-node identifier.
- `parent_node_id` and `child_node_ids` preserve the source mapping's parent/child projection where that projection is directly available.
- `message_id` identifies the independently normalized message associated with the node, or is null for structural nodes.
- Parent/child fields are a projection, not a universal substitute for all graph relationships.
- A node may exist without a message. A message remains independently addressable.

#### 8.3 `graph_edge_record_v1`

One edge record preserves each explicitly observed native relationship between graph endpoints. Edge records are separate from node records so relationships can retain their own type, source locator, ordering, and resolution state.

**Required fields**

```text
schema_id
schema_version
edge_id
document_id
relationship_type
source_endpoint
target_endpoint
edge_ordinal
source_locator
parser_id
parser_version
```

**Optional fields**

```text
native_edge_id
metadata
```

Each endpoint is an object with:

```text
native_node_id
node_id
resolution_status
candidate_node_ids
```

Endpoint semantics:

- `native_node_id` preserves the endpoint identifier exactly as observed. It remains present even when resolution fails.
- `node_id` is the canonical graph-node ID when resolution is unique; otherwise it is null.
- `resolution_status` is one of `resolved`, `unresolved`, or `ambiguous`.
- `candidate_node_ids` preserves candidate canonical node IDs when resolution is ambiguous; it is empty for resolved or unresolved endpoints.
- An unresolved or ambiguous endpoint does not invalidate or delete the edge.
- `relationship_type` preserves the native relationship semantics; it must not be silently rewritten as parent/child.
- `edge_ordinal` preserves deterministic source order within the containing document and is not identity.
- `edge_id` is a canonical document-scoped identity derived from the native edge identity when available, or from a deterministic source-local relationship locator and ordinal when it is not.

The graph-edge model is authoritative for explicit relationships. Parent/child fields on graph-node records are a convenience projection for source formats that expose that structure directly. Cycles, multiple roots, and unresolved endpoints are representable in the general graph model; stricter tree constraints apply only to a declared tree projection/profile.


## 9. Source/document/message/graph manifests

Canonical intake produces the manifest families supported by the source format:

```text
sources_manifest.jsonl
documents_manifest.jsonl
messages_manifest.jsonl
conversation_graphs_manifest.jsonl
graph_nodes_manifest.jsonl
graph_edges_manifest.jsonl
```

The three graph manifests are conditional outputs. They are produced when the source format exposes conversation topology or explicit graph relationships. A source format without graph topology does not need empty graph manifests.

### Manifest responsibilities

- `sources_manifest.jsonl` registers original source objects.
- `documents_manifest.jsonl` identifies canonical logical documents derived from registered sources.
- `messages_manifest.jsonl` contains normalized message records.
- `conversation_graphs_manifest.jsonl` contains one graph envelope per document with graph topology.
- `graph_nodes_manifest.jsonl` contains every native graph node, including nodes without messages.
- `graph_edges_manifest.jsonl` contains every explicitly observed relationship, including relationships with unresolved or ambiguous endpoints.

A document may have messages without graph records. A document with graph topology has one graph envelope; its node and edge manifests preserve the topology and relationships observed in the source.

### Manifest metadata

Each manifest includes a companion metadata record or sidecar containing at least:

```text
manifest_schema_id
manifest_version
record_schema_id
record_count
manifest_hash
created_at_utc
producer_id
producer_version
input_manifest_refs
policy_hash
```

For the source manifest, `input_manifest_refs` may be empty because it is the registration boundary. Every derived manifest identifies its exact upstream manifest IDs/hashes.

The conversation-graph manifest depends on the document manifest. The graph-node manifest depends on the document and conversation-graph manifests. The graph-edge manifest depends on the document, conversation-graph, and graph-node manifests. References from graph nodes to messages resolve against the message manifest. Graph-edge endpoints resolve against the graph-node manifest when possible; unresolved and ambiguous endpoint evidence remains in the edge record.

## 10. `chunk_record_v1`

A chunk record is the canonical handoff between normalized source content and embedding generation.

### Required fields

```text
schema_id
schema_version
chunk_id
document_id
chunk_ordinal
source_spans
content
content_hash
chunker_id
chunker_version
chunk_policy_hash
```

### Optional fields

```text
source_id
language
section
entity_refs
token_count
character_count
metadata
```

### `source_spans`

`source_spans` is an ordered, non-empty array. Each span contains:

```text
message_id
start_offset
end_offset
```

For non-message source formats, a future schema version may permit a typed document/source-unit span object. The v1 chat path uses message IDs.

Offsets are defined against the canonical normalized message `content`, not raw file byte offsets.

### Semantics

- `chunk_id` follows the identity contract and binds document, ordered source spans, content hash, chunker version, and chunk-policy hash.
- `chunk_ordinal` is a deterministic position inside one document build and is not identity.
- `content` is canonical retrieval/embedding text for the chunk.
- `section`, `language`, and `entity_refs` are descriptive/classification metadata and may not replace source provenance.

### Historical correction

The recovered R2 filename format:

```text
<stem>__<sourceid>__<language>_chunk_<index>.txt
```

is not the canonical record. Filenames may be generated for operator convenience, but the JSONL record is authoritative.

## 11. Chunk manifest

Canonical chunk output is represented by:

```text
chunks_manifest.jsonl
chunks_manifest.meta.json
```

The metadata record requires:

```text
manifest_id
manifest_hash
record_count
record_schema_id
source_manifest_hash
document_manifest_hash
message_manifest_hash
chunker_id
chunker_version
chunk_policy_hash
created_at_utc
```

`manifest_id` is deterministically derived from the canonical upstream manifest identities/hashes and chunking-policy identity according to the identity contract.

A downstream embedding job must consume this exact manifest, not recursively scan a chunk directory.

## 12. `embedding_manifest_record_v1`

The embedding manifest binds array rows to canonical chunk identity.

### Required fields

```text
schema_id
schema_version
embedding_build_id
row_index
chunk_id
vector_dimension
vector_dtype
model_id
embedding_policy_hash
```

### Optional fields

```text
model_revision
vector_content_hash
metadata
```

### Semantics

- `row_index` is zero-based and unique within one embedding build.
- `chunk_id` is the canonical identity of the exact chunk represented by that row.
- `vector_dimension` and `vector_dtype` must agree with the physical matrix.
- `model_id` is the canonical model identifier; `model_revision` is required when the model provider exposes a revision necessary for reproducibility.
- `vector_content_hash`, if enabled, hashes the canonical byte representation of that row and provides stronger matrix integrity checking.

## 13. Embedding manifest metadata

Embedding generation produces:

```text
embeddings.npy
embeddings_manifest.jsonl
embeddings_manifest.meta.json
```

The metadata record requires:

```text
embedding_build_id
record_count
chunk_manifest_id
chunk_manifest_hash
embedding_manifest_hash
model_id
model_revision
vector_dimension
vector_dtype
embedding_policy_hash
implementation_id
implementation_version
completed
created_at_utc
```

`completed` is only true after:

- every manifest row exists;
- every row index from `0..record_count-1` appears exactly once;
- physical matrix row count matches `record_count`;
- physical matrix dimension/dtype match metadata;
- every `chunk_id` exists in the referenced chunk manifest;
- no duplicate `chunk_id` exists unless a future policy explicitly allows multiple vectors per chunk.

A correctly shaped `.npy` file alone is never proof of completion.

Runtime checkpoint files are not part of this canonical manifest family.

## 14. `vector_payload_v1`

The vector payload is the contract shared by loader and retrieval.

### Required fields

```text
schema_id
schema_version
chunk_id
document_id
chunk_manifest_id
embedding_build_id
content_hash
```

### Required retrieval material

At least one of the following must be present according to deployment policy:

```text
text
content_ref
```

### Optional fields

```text
source_id
message_ids
section
language
entity_refs
chunk_ordinal
metadata
```

### Semantics

- `chunk_id` is always a string canonical CICS ID.
- vector-store point ID may be integer, UUID, or store-specific, but is not canonical identity.
- `content_ref`, when used, is a portable manifest/content-addressed reference, not an absolute local chunk path.
- retrieval must never re-scan or re-sort local chunk files to resolve a hit.
- loader and query validate the same schema version.

This directly eliminates the recovered R2 defect where the loader emitted a string `chunk_id` while the query treated it as an integer filesystem index.

## 15. Vector collection build metadata

A vector-store rebuild produces a portable build receipt outside the database itself containing at least:

```text
vector_build_id
vector_payload_schema_id
chunk_manifest_id
chunk_manifest_hash
embedding_build_id
embedding_manifest_hash
collection_logical_name
vector_dimension
distance_metric
record_count
created_at_utc
status
```

Deployment-specific host, port, container ID, physical collection UUID, or filesystem state may be recorded separately but does not participate in portable data identity unless required by a future receipt version.

## 16. `artifact_metadata_v1`

Artifact metadata represents the current governed state of one artifact.

### Required fields

```text
schema_id
schema_version
artifact_id
status
content_hash
created_at_utc
created_by
current_revision
```

### Optional fields

```text
filename
media_type
staging_locator
committed_locator
source_evidence_refs
notes
```

### Semantics

- `artifact_id` is assigned once at staging and never changes through state transitions.
- `content_hash` describes the current governed content revision.
- `current_revision` starts at 1 and increments only under an explicit revision operation defined by a future artifact service contract.
- filesystem locators are deployment attributes and are not identity.
- state must be one of the artifact lifecycle states approved by the consolidated state machine.

## 17. `artifact_event_v1`

Artifact audit history is append-only and separate from mutable current-state metadata.

### Required fields

```text
schema_id
schema_version
event_id
artifact_id
event_type
occurred_at_utc
actor
from_status
to_status
content_hash
```

### Optional fields

```text
reason
revision
previous_content_hash
source_evidence_refs
operation_metadata
```

### Event types

The initial vocabulary includes:

```text
STAGED
APPROVED
REJECTED
PROMOTED
CONTENT_REVISED
DELETED_FROM_STAGING
DELETED_FROM_COMMITTED
PURGED
```

The exact legal state transitions remain governed by the artifact state machine; the event vocabulary records what happened.

Destructive operations must produce an audit event before/atomically with the destructive mutation according to the implementation contract. A purge must not erase its own audit history.

## 18. Artifact event log

Canonical artifact governance maintains an append-only logical event stream keyed by `artifact_id`.

The physical storage format may initially be JSONL, SQLite, or another transactional store, but export/rebuild must produce canonical event records conforming to `artifact_event_v1`.

The current-state metadata record must be reconcilable from event history. Divergence between current metadata and event history is an integrity failure, not something reporting code silently ignores.

## 19. `entity_v1`

The recovered R2 entity schema is retained conceptually but tightened around immutable identity and evidence authority.

### Required fields

```text
schema_id
schema_version
entity_id
entity_type
canonical_name
authority_level
status
evidence_refs
```

### Optional fields

```text
aliases
parent_entity_id
related_entity_ids
notes
policy_refs
```

### Identity rule

`entity_id` is explicitly governed and immutable. It is not generated at runtime from `canonical_name`.

### Authority levels

Initial authority vocabulary:

```text
authoritative
supporting
inferred
```

### Evidence references

Every authoritative or supporting entity record must identify the evidence/policy basis through typed references using canonical CICS IDs or governed repository/project references.

A minimum evidence-ref shape is:

```text
ref_type
ref
role
```

Examples of `ref_type` may include:

```text
source_id
document_id
chunk_id
repository
folder_policy
project_index
charter
manual_decision
```

`manual_decision` must refer to a durable governed decision record or explicit registry policy entry, not an undocumented in-memory assertion.

### Historical correction

RAG mention frequency, regex matches, and heuristic qualification may create `inferred` candidates in future work but cannot directly create `authoritative` entities.

## 20. Entity registry manifest

The authoritative registry is a canonical JSONL manifest:

```text
entity_registry.jsonl
entity_registry.meta.json
```

Registry metadata requires:

```text
registry_id
registry_hash
record_count
entity_schema_id
registry_policy_id
registry_policy_hash
created_at_utc
```

Records are ordered by immutable `entity_id`.

Aliases and display-name changes may alter registry hash/version but must not alter entity IDs.

## 21. Corpus taxonomy and classification

R3’s recovered `section`, `authority_level`, `language`, and `project` fields remain useful concepts, but the recovered engineering-corpus enum set is not universal CICS schema authority.

Canonical policy therefore distinguishes:

- structural identity/provenance fields defined in schemas;
- corpus-specific classification vocabularies defined by versioned processing policy.

A chunk/source/document schema may contain values such as `section` or `language`, but validation against a particular allowed vocabulary belongs to the selected corpus policy version unless the vocabulary is truly universal.

This prevents the 28-section engineering taxonomy from becoming a permanent hard-coded requirement for chat corpora or future source types.

## 22. Content location and runtime locator records

Portable manifests deliberately exclude required absolute paths. Runtime still needs to know where bytes live.

CICS therefore treats physical location as a separate deployment concern. A runtime locator record may map canonical IDs to current physical locations, for example:

```text
source_id -> /mounted/archive/file.json
chunk_manifest_id -> /runtime/builds/.../chunks_manifest.jsonl
embedding_build_id -> /runtime/builds/.../embeddings.npy
artifact_id -> configured staging/committed path
```

Locator records are mutable deployment state. Changing them does not alter the portable manifest or object identity.

## 23. Manifest dependency graph

The canonical intake and retrieval path is:

```text
registered source bytes
       |
       v
sources_manifest
       |
       v
documents_manifest
       |
       +------------------------------+
       |                              |
       v                              v
messages_manifest           conversation_graphs_manifest
       |                              |
       |                              v
       |                       graph_nodes_manifest
       |                              |
       |                              v
       |                       graph_edges_manifest
       |                              |
       +---------------+--------------+
                       |
                       v
                chunks_manifest
                       |
                       v
          embeddings_manifest + embeddings.npy
                       |
                       v
          vector build receipt / vector payloads
                       |
                       v
          retrieval results by canonical chunk_id
```

Graph manifests are conditional outputs for source formats that expose graph topology. Their presence preserves conversational structure; they do not force generic RAG chunking to interpret every relationship.

Dependency rules:

- The source manifest is the registration boundary.
- The document manifest references the source manifest.
- The message manifest references the document manifest.
- The conversation-graph manifest references the document manifest.
- The graph-node manifest references the document and conversation-graph manifests; non-null message references resolve against the message manifest.
- The graph-edge manifest references the document, conversation-graph, and graph-node manifests. Resolved endpoints identify graph nodes; unresolved/ambiguous endpoints retain native identifiers and resolution evidence.
- The chunk manifest references the normalized source records it consumes. Graph context may be attached where useful, but graph manifests are not mandatory for source formats without graph topology.
- The embedding manifest references the chunk manifest.
- Vector build receipts and payloads reference their corresponding embedding and chunk builds.

Every dependency is an explicit manifest/hash reference. No stage may substitute an independently regenerated directory listing for a referenced upstream manifest.

## 24. Rebuild semantics

A deterministic rebuild must produce the same canonical manifest bytes when all identity-affecting inputs and processing policy are unchanged.

A rebuild is expected to produce a different manifest/build identity when any of the following changes materially:

- registered source bytes;
- parser/canonicalization version;
- normalized source-unit structure;
- chunking algorithm/version or policy;
- embedding model/revision or semantic embedding policy;
- schema version where canonical record meaning changes;
- registry policy/evidence set.

Machine path moves, Qdrant host changes, checkpoint location changes, log location changes, and other deployment-only changes must not create new logical source/document/chunk IDs.

## 25. Validation requirements

Canonical validators must enforce the complete selected schema rather than a hand-written subset that silently ignores constraints.

Validation gates include:

### Structural validation

- required fields;
- field types;
- enum/pattern/const constraints;
- additional-property policy;
- ID namespace prefix;
- timestamp format.

### Referential validation

- Every `document.source_id` references an existing source.
- Every `message.document_id` references an existing document.
- Every conversation-graph record references an existing document; at most one graph envelope exists per document.
- Every graph-node record references the graph envelope and document to which it belongs.
- Every non-null graph current-node reference resolves to a node in the same document.
- Every non-null graph-node message reference resolves to a message in the same document; a message is associated with at most one graph node within a document.
- For the declared ChatGPT mapping-tree projection, every non-null parent and child reference resolves within the same document, parent/child references are reciprocal, and the non-empty projection has one root with all nodes reachable and no cycles.
- Those single-root/acyclic constraints apply only to the mapping-tree projection. They are not universal constraints on graph-edge records.
- Every graph-edge record references an existing document and graph envelope.
- Every resolved graph-edge endpoint references a graph node in the same document.
- A resolved endpoint has a non-null `node_id` and no candidate list; an unresolved endpoint has a null `node_id` and no candidates; an ambiguous endpoint has a null `node_id` and retains its candidate node IDs.
- Unresolved and ambiguous graph-edge endpoints remain valid preserved evidence and must not be rejected or discarded solely because they do not resolve.
- Every chunk source span references an existing message/source unit.
- Every embedding record references an existing chunk.
- Every vector payload references an existing chunk and embedding build.
- Every artifact event references an existing artifact.
- Entity relationships reference known entities or explicitly permitted external references.

### Sequence validation

- `source_order` deterministic/unique within document where required;
- `chunk_ordinal` contiguous according to selected chunk policy;
- embedding `row_index` unique and contiguous;
- manifest record order matches canonical ordering rule.

### Integrity validation

- content hashes match content;
- manifest metadata hash matches exact manifest bytes;
- matrix dimensions/counts match embedding manifest;
- build references match upstream manifest IDs/hashes.

## 26. Generated state versus canonical records

The following are canonical portable records or receipts and may be preserved when appropriate:

- source/document/message/chunk manifests;
- manifest metadata/receipts;
- entity registry and policy;
- artifact metadata/event exports;
- safe schemas;
- build receipts containing no secrets or machine-private information.

The following remain runtime/generated state and are not automatically committed to the source repository:

- raw private chat exports;
- generated chunk payload directories when the manifest can reproduce/reference them;
- embedding `.npy` matrices;
- Qdrant database files;
- mutable checkpoint files;
- logs;
- caches;
- virtual environments;
- machine locator mappings containing private paths/endpoints.

## 27. Donor promotion consequences

This contract resolves the adaptation requirements for the recovered components.

### R3 `manifest_builder.py`

Promote only after replacing absolute-path record identity/order with the source/document manifest chain and canonical ID ordering.

### R3 `metadata_validator.py`

Do not preserve its partial schema implementation as the canonical validator. Canonical validation must enforce the complete selected schema.

### R3 `determinism_verifier.py`

Its repeat-build/byte-compare concept remains valid, but verification targets canonical manifest bytes and additionally checks portable identity across location moves in integration tests.

### R3 `audit_report.py`

Adapt reports to canonical manifest families and referential/integrity checks instead of only section/language distributions.

### R2 `chunk_chat_corpus.py`

Adapt it to consume normalized message/document manifests and emit `chunk_record_v1`; do not preserve filename-derived identity or destructive directory clearing as the contract.

### R2 `create_embeddings.py`

Adapt it to consume `chunks_manifest.jsonl` and emit `embedding_manifest_record_v1` plus build metadata. Filesystem sorting is removed as row authority.

### R2 Qdrant loader

Adapt it to validate embedding/chunk manifests and emit `vector_payload_v1` payloads. Absolute `chunk_path` is not canonical payload identity.

### R2 query

Rewrite its interface against `vector_payload_v1`; it consumes `chunk_id` directly and never treats it as a list index.

### R1 artifact lifecycle

Preserve state-machine behavior, but current metadata uses `artifact_metadata_v1` and all state/destructive operations emit `artifact_event_v1`.

### R2 registry builder

Retain the explicit-authority direction but emit `entity_v1` records from declarative policy/evidence with immutable declared IDs.

## 28. Proposed schema-to-source mapping

When source promotion begins, schema ownership maps to modules as follows:

```text
schemas/source_record_v1.json
schemas/document_record_v1.json
schemas/message_record_v1.json
schemas/conversation_graph_record_v1.json
schemas/graph_node_record_v1.json
schemas/graph_edge_record_v1.json
    -> src/cics/corpus/manifest.py + validation.py
       src/cics/graph/validation.py

schemas/chunk_record_v1.json
    -> src/cics/corpus/chat_chunking.py + manifest.py

schemas/embedding_manifest_record_v1.json
    -> src/cics/embeddings/generator.py + manifest.py

schemas/vector_payload_v1.json
    -> src/cics/vector/interface.py + qdrant_store.py
       src/cics/retrieval/query.py

schemas/artifact_metadata_v1.json
schemas/artifact_event_v1.json
    -> src/cics/artifacts/metadata.py + service.py + reporting.py

schemas/entity_v1.json
    -> src/cics/registry/builder.py + policy.py
```

The physical Python modules do not become the schema authority. The schema files and this contract define the cross-module interface.

## 29. Acceptance gate

The schema/manifest contract is considered consolidated when canonical implementation obeys all of the following:

- source, document, message, graph-node, graph-edge, and chunk identities are explicit fields;
- graph-node records preserve structural nodes independently of message records;
- graph-edge records preserve observed relationship types and unresolved/ambiguous endpoints;
- tree-only constraints are applied only to an explicitly selected mapping-tree projection;
- no canonical record requires an absolute machine path;
- every derived stage identifies the upstream manifest/build it consumed;
- manifest hashing uses canonical serialized bytes;
- record order is canonical and independent of filesystem path order;
- chunk records preserve message/source spans and content hash;
- embedding rows explicitly bind `row_index` to `chunk_id`;
- vector loader/query share exactly one payload schema;
- artifact current state is separate from append-only audit events;
- entity IDs are immutable declared keys, not display-name slugs;
- corpus-specific taxonomies are policy rather than universal hard-coded schema assumptions;
- full structural, referential, sequence, and integrity validation exists before downstream processing;
- runtime locators/state remain separate from portable manifests.

### Graph implementation status

The current `validate_conversation_graph` implementation validates a strict, resolved parent/child tree projection: one root, reciprocal parent/child references, complete reachability, and no cycles. It does not yet validate the general graph-edge record family or unresolved/ambiguous endpoints. The graph-edge schema, document-scoped edge identity helper, and schema tests now exist. Parser emission of graph-edge records and an edge-integrity validator remain unimplemented. Full export-domain graph preservation and the source-promotion gate remain blocked until those pieces exist and are tested.

## 30. Gate after this document

With identity/configuration and schema/manifest contracts defined, the repository has enough design authority to begin **controlled source promotion** from the KEEP/ADAPT donor set.

Promotion must still follow dependency order:

1. canonical configuration/provenance foundation;
2. schema files and validation infrastructure;
3. R3 corpus-control foundation;
4. R1 artifact lifecycle;
5. R2 chat chunking;
6. R2 embeddings;
7. R2 vector/retrieval;
8. R2 registry.

No missing feature should be invented merely to make the promoted donor code appear complete. After salvageable donor implementation is consolidated and tested, remaining gaps are reassessed as actual rebuild work.

The repository already contains a limited canonical `src/` foundation, including provenance identity and graph-tree validation. This document does not authorize wholesale donor promotion; each additional donor component remains gated by the dependency order and acceptance criteria above.(deck@ExosSteamDeck chat_intelligence_and_continuity_system)$

## Assistant

This contract gives us a much clearer path. It also contains an important distinction: **the design contract is largely defined, but implementation acceptance is not yet complete.**

I see three things we need to preserve:

1. **Canonical identity and manifests are authoritative.** Filesystem paths, directory ordering, and filenames cannot become identity.
2. **Normalized messages are the input to chat chunking.** We must preserve roles, ordering, timestamps, content, and source spans.
3. **Conversation topology is a separate preservation concern.** The graph-edge parser and general edge-integrity validator are explicitly unfinished.

That third item matters. We shouldn't silently discard graph information just to reach chunking sooner. But we should also avoid making unrelated artifact, registry, or vector-store work a prerequisite for the first valid chunking implementation.

I want to establish exactly how much of the schema contract is already enforced by code before choosing the next donor component.

Run this read-only command:

```bash
sed -n '1,280p' tests/unit/test_schemas.py
```

We'll compare its actual coverage against the contract's acceptance criteria, identify what's already satisfied, and isolate the remaining blockers to chunking.

No code changes yet.

## User

import json \
from pathlib import Path \
&#x20;\
import pytest \
from jsonschema import Draft202012Validator, ValidationError \
&#x20;\
&#x20;\
SCHEMA_ROOT = Path(\_\_file\_\_).resolve().parents[2] / "schemas" \
&#x20;\
EXPECTED_SCHEMAS = { \
&#x20;   "source_record_v1.json", \
&#x20;   "document_record_v1.json", \
&#x20;   "message_record_v1.json", \
&#x20;   "conversation_graph_record_v1.json", \
&#x20;   "graph_node_record_v1.json", \
&#x20;   "graph_edge_record_v1.json", \
&#x20;   "chunk_record_v1.json", \
&#x20;   "embedding_manifest_record_v1.json", \
&#x20;   "vector_payload_v1.json", \
&#x20;   "artifact_metadata_v1.json", \
&#x20;   "artifact_event_v1.json", \
&#x20;   "entity_v1.json", \
} \
&#x20;\
&#x20;\
def load_schema(filename: str) -> dict: \
&#x20;   return json.loads( \
&#x20;       (SCHEMA_ROOT / filename).read_text(encoding="utf-8") \
&#x20;   ) \
&#x20;\
&#x20;\
def graph_node_record() -> dict: \
&#x20;   return { \
&#x20;       "schema_id": "cics.graph_node_record.v1", \
&#x20;       "schema_version": 1, \
&#x20;       "node_id": "node\_" + "a" \* 64, \
&#x20;       "document_id": "doc\_" + "b" \* 64, \
&#x20;       "native_node_id": "native-node-1", \
&#x20;       "parent_node_id": None, \
&#x20;       "child_node_ids": [], \
&#x20;       "message_id": None, \
&#x20;       "source_locator": { \
&#x20;           "locator_type": "conversation_graph_node", \
&#x20;           "value": "native-node-1", \
&#x20;       }, \
&#x20;       "parser_id": "chatgpt_export", \
&#x20;       "parser_version": "1.0.0", \
&#x20;   } \
&#x20;\
&#x20;\
def conversation_graph_record() -> dict: \
&#x20;   return { \
&#x20;       "schema_id": "cics.conversation_graph_record.v1", \
&#x20;       "schema_version": 1, \
&#x20;       "document_id": "doc\_" + "b" \* 64, \
&#x20;       "current_node_id": "node\_" + "a" \* 64, \
&#x20;       "source_locator": { \
&#x20;           "locator_type": "conversation", \
&#x20;           "value": "native-conversation-1", \
&#x20;       }, \
&#x20;       "parser_id": "chatgpt_export", \
&#x20;       "parser_version": "1.0.0", \
&#x20;   } \
&#x20;\
&#x20;\
&#x20;\
def graph_edge_record() -> dict: \
&#x20;   return { \
&#x20;       "schema_id": "cics.graph_edge_record.v1", \
&#x20;       "schema_version": 1, \
&#x20;       "edge_id": "edge\_" + "a" \* 64, \
&#x20;       "document_id": "doc\_" + "b" \* 64, \
&#x20;       "relationship_type": "parent_child", \
&#x20;       "source_endpoint": { \
&#x20;           "native_node_id": "native-parent", \
&#x20;           "node_id": "node\_" + "c" \* 64, \
&#x20;           "resolution_status": "resolved", \
&#x20;           "candidate_node_ids": [], \
&#x20;       }, \
&#x20;       "target_endpoint": { \
&#x20;           "native_node_id": "native-missing", \
&#x20;           "node_id": None, \
&#x20;           "resolution_status": "unresolved", \
&#x20;           "candidate_node_ids": [], \
&#x20;       }, \
&#x20;       "edge_ordinal": 0, \
&#x20;       "source_locator": { \
&#x20;           "locator_type": "mapping_edge", \
&#x20;           "value": "native-parent/children/0", \
&#x20;       }, \
&#x20;       "parser_id": "chatgpt_export", \
&#x20;       "parser_version": "1.0.0", \
&#x20;   } \
&#x20;\
&#x20;\
def test_graph_edge_record_preserves_unresolved_endpoint() -> None: \
&#x20;   schema = load_schema("graph_edge_record_v1.json") \
&#x20;   Draft202012Validator(schema).validate(graph_edge_record()) \
&#x20;\
&#x20;\
def test_graph_edge_record_preserves_ambiguous_endpoint_candidates() -> None: \
&#x20;   schema = load_schema("graph_edge_record_v1.json") \
&#x20;   record = graph_edge_record() \
&#x20;   record["target_endpoint"] = { \
&#x20;       "native_node_id": "native-ambiguous", \
&#x20;       "node_id": None, \
&#x20;       "resolution_status": "ambiguous", \
&#x20;       "candidate_node_ids": ["node\_" + "d" \* 64, "node\_" + "e" \* 64], \
&#x20;   } \
&#x20;\
&#x20;   Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_edge_record_rejects_invalid_endpoint_identity() -> None: \
&#x20;   schema = load_schema("graph_edge_record_v1.json") \
&#x20;   record = graph_edge_record() \
&#x20;   record["source_endpoint"]["node_id"] = "msg\_" + "c" \* 64 \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_edge_record_rejects_undeclared_properties() -> None: \
&#x20;   schema = load_schema("graph_edge_record_v1.json") \
&#x20;   record = graph_edge_record() \
&#x20;   record["unexpected_field"] = "not allowed" \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_required_schema_family_exists() -> None: \
&#x20;   actual = {path.name for path in SCHEMA_ROOT.glob("\*.json")} \
&#x20;   assert EXPECTED_SCHEMAS <= actual \
&#x20;\
&#x20;\
def test_schema_family_is_valid_draft_2020_12() -> None: \
&#x20;   for path in sorted(SCHEMA_ROOT.glob("\*.json")): \
&#x20;       schema = json.loads(path.read_text(encoding="utf-8")) \
&#x20;       Draft202012Validator.check_schema(schema) \
&#x20;       assert schema["additionalProperties"] is False \
&#x20;\
&#x20;\
def test_graph_node_record_accepts_root_without_message() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;   Draft202012Validator(schema).validate(graph_node_record()) \
&#x20;\
&#x20;\
def test_graph_node_record_accepts_ordered_children_and_message() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;   record = graph_node_record() \
&#x20;   record.update( \
&#x20;       { \
&#x20;           "parent_node_id": "node\_" + "c" \* 64, \
&#x20;           "child_node_ids": [ \
&#x20;               "node\_" + "d" \* 64, \
&#x20;               "node\_" + "e" \* 64, \
&#x20;           ], \
&#x20;           "message_id": "msg\_" + "f" \* 64, \
&#x20;       } \
&#x20;   ) \
&#x20;\
&#x20;   Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_node_record_requires_explicit_nullable_fields() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;\
&#x20;   for field in ("parent_node_id", "child_node_ids", "message_id"): \
&#x20;       record = graph_node_record() \
&#x20;       del record[field] \
&#x20;\
&#x20;       with pytest.raises(ValidationError): \
&#x20;           Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_node_record_rejects_invalid_references() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;\
&#x20;   invalid_cases = ( \
&#x20;       ("node_id", "msg\_" + "a" \* 64), \
&#x20;       ("parent_node_id", "doc\_" + "b" \* 64), \
&#x20;       ("message_id", "node\_" + "c" \* 64), \
&#x20;       ("child_node_ids", ["node_invalid"]), \
&#x20;   ) \
&#x20;\
&#x20;   for field, value in invalid_cases: \
&#x20;       record = graph_node_record() \
&#x20;       record[field] = value \
&#x20;\
&#x20;       with pytest.raises(ValidationError): \
&#x20;           Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_node_record_rejects_duplicate_children() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;   record = graph_node_record() \
&#x20;   child_id = "node\_" + "d" \* 64 \
&#x20;   record["child_node_ids"] = [child_id, child_id] \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_graph_node_record_rejects_undeclared_properties() -> None: \
&#x20;   schema = load_schema("graph_node_record_v1.json") \
&#x20;   record = graph_node_record() \
&#x20;   record["unexpected_field"] = "not allowed" \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_conversation_graph_record_accepts_current_node() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   Draft202012Validator(schema).validate(conversation_graph_record()) \
&#x20;\
&#x20;\
def test_conversation_graph_record_accepts_null_current_node() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   record = conversation_graph_record() \
&#x20;   record["current_node_id"] = None \
&#x20;\
&#x20;   Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_conversation_graph_record_requires_explicit_current_node() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   record = conversation_graph_record() \
&#x20;   del record["current_node_id"] \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_conversation_graph_record_rejects_invalid_current_node_id() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   record = conversation_graph_record() \
&#x20;   record["current_node_id"] = "msg\_" + "a" \* 64 \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
&#x20;\
&#x20;\
def test_conversation_graph_record_rejects_undeclared_properties() -> None: \
&#x20;   schema = load_schema("conversation_graph_record_v1.json") \
&#x20;   record = conversation_graph_record() \
&#x20;   record["unexpected_field"] = "not allowed" \
&#x20;\
&#x20;   with pytest.raises(ValidationError): \
&#x20;       Draft202012Validator(schema).validate(record) \
(**deck@ExosSteamDeck chat_intelligence_and_continuity_system**)$ \
&#x20;\
&#x20;

## Assistant

The schema tests establish a useful foundation, but they test **individual record validity**, not yet the integrity of a complete corpus.

### What is already covered

- All 12 required schema files exist and validate as Draft 2020-12 schemas.
- All schemas reject undeclared properties.
- Graph-node tests cover structural nodes without messages, ordered children, nullable fields, reference formats, and duplicate children.
- Conversation-graph tests cover a present or null current node and reject invalid IDs.
- Graph-edge tests cover resolved/unresolved endpoints, ambiguous candidates, invalid endpoint identity, and undeclared fields.

That confirms the graph record *formats* are testable. It does not confirm that the parser emits those records or that relationships between records are validated.

### What this tells us about the chunking gate

There are two distinct responsibilities:

1. **Message-to-chunk integrity:** every chunk must reference valid normalized messages and preserve exact source spans.
2. **Conversation topology preservation:** graph nodes, edges, unresolved endpoints, and ambiguous relationships must survive intake and remain auditable.

We should not discard the second responsibility to accelerate the first. But we should establish whether it must be implemented inside the chunking path or can be completed as a parallel intake requirement. That is an architectural dependency question, not a reason to weaken the contract.

### Coverage gaps

The other schema families are not directly exercised by the tests shown:

- Source, document, and message records
- Chunk records and source-span constraints
- Embedding manifest records
- Vector payload records
- Artifact metadata and events
- Entity records

The global schema check verifies that those schemas are syntactically valid. It does not verify that representative records pass or malformed records fail. We also have no evidence here of cross-record validation: referential integrity, manifest hashes, canonical ordering, or chunk-span bounds.

**Next step: inspect the existing validation and parser implementation before adding tests or code.** I don't want to create a second validator if the repository already has one.

Run this single command from the CICS repository root:

```bash
find src/cics -type f -name '*.py' -print | sort
```

Paste the output. We'll identify the existing implementation boundaries and then trace the actual intake path.
