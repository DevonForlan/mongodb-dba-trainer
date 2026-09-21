# Course Material Inventory (V1.1 Phase B)

A read-only inventory of the `mongoDB上課/` folder (no original course-material files were
modified). The goal is to first establish what's actually in this batch of material, before
deciding what's genuinely relevant to MongoDB Associate DBA Certification / practical DBA
skills (see the classification results in
[`course-material-dba-mapping.md`](course-material-dba-mapping.md)).

## 0. Security Note (read this section first)

While scanning, two files that appear to contain real credentials were found in the folder.
**Their contents were not read or recorded in any way**:

- `messageImage_1767750187778.jpg` — a screenshot showing what looks like a real database
  username and password (displayed in plain text).
- `使用者帳密.docx` ("Username and Password") — the filename alone marks it as a credentials
  file, so it was skipped entirely and never opened.

**You should remove these two files from the course-material folder, or store them
encrypted** — they have nothing to do with the course content and being mixed into the same
folder means they could easily be swept up along with the rest (for example, if the whole
folder is ever uploaded to some third-party service in the future, these two files would go
along with it).

## 1. Total File Count and Parsing Status

- Total files under the folder (including macOS system noise): 283
- After excluding `.DS_Store` and the AppleDouble leftovers under `__MACOSX/` (these aren't
  content — they're filesystem noise left behind by macOS compression/decompression), the
  actual content files number around 140, but a large portion of these are **duplicate copies
  of the same course material** (see "Note on Duplicate Copies" below).
- **Distinct course modules after deduplication**: roughly 33 PDF/txt course-material files
  (32 course-module PDFs + 1 Atlas sign-up steps PDF), spanning 11 course codes.
- Additional standalone files (not course modules): 2 images (1 read, 1 credentials
  screenshot skipped), 2 pptx files, 1 docx (credentials, skipped), 1 doc (RTF format, see the
  unparseable-files list below), 1 txt (instructor contact info).

### Note on Duplicate Copies

Under `mongoDB上課/`, the same batch of courses (DEV400, MDB100_0107, MDB200, MDB300) exists
**simultaneously** in:
1. The folder root (e.g. `mongoDB上課/MDB100 - MongoDB Database and Security_0107/`)
2. The extracted folder from `mongoDB上課/【全教材】04教育訓練教材/<course>.zip` (e.g.
   `【全教材】04教育訓練教材/MDB100 - MongoDB Database and Security/...`)

These two copies are duplicates of the same material, not different versions. This inventory
treats the version under `【全教材】04教育訓練教材/` as authoritative (because it contains
additional courses not present at the root — DEV500, DA610, DA640, DS110, OA620, OA630,
OFS400 — the duplicate copies at the root are not listed again separately.

## 2. Files That Could Not Be Parsed (explicitly listed — nothing here was falsely treated as "read")

| File | Format | Reason it couldn't be parsed |
|---|---|---|
| `題庫/必考.doc` | The extension is `.doc`, but the actual content is **RTF format** (`{\rtf1...`), with an embedded font table and one binary PNG image | No RTF-specific parsing tool is available locally (`unrtf` doesn't exist), and `antiword` explicitly reported "not a Word document, possibly RTF." Attempting to strip RTF control codes with a quick script produced output mixed with large amounts of font-table metadata and binary image data — not reliable plain text — **so this output was not treated as content that had actually been read**. If this file's content matters (the filename "必考" — "Must-Know" — suggests it may be a list of key exam points), consider opening it in Word/LibreOffice and saving it as `.txt` or `.pdf`, and it can then be re-read. |
| `使用者帳密.docx` | docx | Deliberately not read — the filename itself indicates it's a credentials file; see the security note above |
| `messageImage_1767750187778.jpg` | jpg | Deliberately not read — the content is a screenshot of real credentials; see the security note above |
| `OA620 - 02 - Ops Manager Sizing, Installation and Configuration.docx` | docx | Not opened separately — a PDF with the same name and number (`Student Handouts/OA620 - 02 - ....pdf`) was already read, and this is presumed to be a docx version of the same content, so it wasn't parsed separately to avoid duplication. If that assumption is wrong (the docx version actually has different content), let me know and I can read it separately to confirm. |

## 3. Course Module Inventory

Each course code below is a course unit (course code) from MongoDB's official training
curriculum, with a summary of the actual content found in each module. **How this was read**:
the txt-format "Instructor Handouts" are actually scripts of "slide number + commands the
instructor types live," not the full course content — the real course content lives in the
PDF-format "Student Handouts" (the slides themselves), so this inventory's read on major
topics is based mainly on the PDF content.

### MDB100 - MongoDB Database and Security (4 modules)

| Module | Type | Major Topics (as actually read) |
|---|---|---|
| 01 - Introduction to MongoDB and Atlas | PDF | Why a new Database, MongoDB Terminology, Benefits of MongoDB, When to use MongoDB, MongoDB vs RDBMS, The MongoDB Atlas Platform |
| 02 - Storage and Retrieval Part 1 | PDF | Creating Documents (insertOne), Reading Documents, Cursors |
| 03 - Storage and Retrieval Part 2 | PDF | Range/Logic Operators (e.g. $gt), Updating Documents (absolute/relative/conditional changes), Deleting Documents |
| 04 - Security | PDF | Authentication mechanisms, Authorization, Roles, Encryption, Auditing, other security measures |

### MDB200 - MongoDB Optimization and Performance (4 modules)

| Module | Type | Major Topics |
|---|---|---|
| 01 - Indexes and Optimization Part 1 | PDF | How indexes work, when to use them, how MongoDB uses indexes, index types and options, performance and limitations, compression |
| 02 - Indexes and Optimization Part 2 | PDF | Multikey Indexes (array indexes), indexing arrays of documents, Geospatial indexes (Cartesian/Spherical), Indexing Design Fundamentals |
| 03 - Finding Slow Operations with Logs and Metrics | PDF | Database Performance Monitoring, Database Logs, Log File Format, Database Profiler, System/DB Monitoring, Causes of Slow Operations |
| 04 - Intro to Atlas Search and Atlas Vector Search | PDF | What Atlas Search is, how to configure an Atlas Search Index, Atlas Vector Search, RAG use cases |

### MDB300 - MongoDB Production Readiness (5 modules)

| Module | Type | Major Topics |
|---|---|---|
| 01 - Replication Part 1 | PDF | Replication concepts, replica set components, the concept of majority, how elections happen, Read Concerns/Preferences |
| 02 - Replication Part 2 | PDF | Majority/Quorum in depth, RAFT-based election mechanism, Arbiter, Durability/Write Concern |
| 03 - Sharding Part 1 | PDF | Sharding concepts, horizontal vs. vertical scaling, sharded-cluster components, Shard Key, how sharding works |
| 04 - Sharding Part 2 | PDF | Shard Key Range/Cardinality, moveRange, sharding strategies (including a zone case study), how drivers interact with a sharded cluster |
| 05 - Basic Backup Options | PDF | Why backups matter, backup planning, backup methods, `mongodump`/`mongorestore`, filesystem backups |

### OFS400 - Ops Manager Admin (4 modules)

| Module | Type | Major Topics |
|---|---|---|
| 01 - Ops Manager Intro and Agent Installation | PDF | What Ops Manager is, how to access it, Cloud Manager, Organizations/Projects/Users, Automation Agents |
| 02 - Ops Manager Creating Users and Clusters | PDF | Cluster Security (enabling SCRAM-SHA, creating users, enabling TLS), configuring/deploying a replica set, the Data Explorer in Ops Manager |
| 03 - Ops Manager Performance and Metrics | PDF | Ops Manager monitoring (Real-time Performance Panel, DB Metrics, Alerts, DB Logs), Ops Manager Profiler, Performance Advisor |
| 04 - Ops Manager LDAP, Backups and Administration | PDF | Advanced security (**LDAP explicitly marked deprecated**, OIDC), Backup and Restore (enabling backups, adjusting the Snapshot Schedule), Ops Manager Administration (Alerts/Audits/Diagnostic Archives) |

### OA630 - Self-Hosted Security (1 full version + 1 condensed version)

| Module | Type | Major Topics |
|---|---|---|
| 01 - Self-Hosted Security - Full version | PDF | Setup and Installation, Access Control, Replica Sets (from a security angle), Encryption At Rest, Network Hardening, Auditing, Secure Configuration, Migrating to Automation |
| 02 - Self-Hosted Security (condensed version) | PDF | Content overlaps with the Full version (no independent "Topics we cover" slide, presumed to be a shortened version of the same material) |

### OA620 - Ops Manager Sizing, Installation and Configuration (2 files)

| Module | Type | Major Topics |
|---|---|---|
| 01 (pptx, only format available) | pptx | Ops Manager Components (Oplog Store, S3/Blockstore/Filestore, Backup Daemon), Installation & Configuration, enabling HTTPS/TLS, deploying a replica set (via Ops Manager), Monitoring (Automation Agent) |
| 02 | PDF + docx (docx not read separately, see the unparseable-files table above) | "This course will install and configure a full production-ready Ops Manager with a working backup" — a hands-on, deployment-focused walkthrough |

### DEV400 - MongoDB Developer Extension (4 modules, developer-oriented)

| Module | Type | Major Topics |
|---|---|---|
| 01 - Advanced Storage and Retrieval | PDF | Array Queries, Array Updates, Expressive Updates, Upsert Operations, findOneAndUpdate |
| 02 - Aggregation | PDF | Basic aggregations, aggregation stages/expressions, Join and Group stages, database internal stats, aggregation optimization/memory usage |
| 03 - Schema Design | PDF | BSON, Container Types (Array vs. Document), Document Design Fundamentals, Linking Models, Payload/Process Fields, Dynamic Schemas, Schema Design Patterns |
| 04 - Time Series | PDF | What time series are, how MongoDB supports them, configuration options, how to query them |

### DEV500 - Data Modeling & Schema Design (1 module, developer-oriented)

| Module | Type | Major Topics |
|---|---|---|
| 01 | PDF | Modeling for MongoDB, Database Tools, Design Patterns, Anti-Patterns |

### DA610 - Advanced Queries and Data Processing (2 files, developer-oriented)

| Module | Type | Major Topics |
|---|---|---|
| 01 - Full version | PDF | Querying in MongoDB, Aggregation Stages and Expressions (Summarization/Connection/Output/Management stages), List Comprehension, programmatically generating queries/pipelines, `$let`, updating via aggregation pipeline |
| 02 (condensed version) | PDF | Content overlaps with the Full version (exercise-focused) |

### DA640 - Application Optimization (2 files, developer/application-performance oriented)

| Module | Type | Major Topics |
|---|---|---|
| 01 - Full version | PDF | Python 101 for coders, workshop task, Test Harness, Indexes (from an application-performance angle), optimizing schemas |
| 02 (condensed version) | PDF | A shortened version of the same workshop exercise |

### DS110 - Atlas Search and Vector Search (4 modules, search/AI-focused)

| Module | Type | Major Topics |
|---|---|---|
| 01 - Introduction to MongoDB and Atlas | PDF | Overlaps with MDB100-01 (the same "Why MongoDB" intro slides) |
| 02 - Atlas Search | PDF | Accessing Atlas Search, Atlas Search Indexes, search operators, combining operators, Autocomplete/Highlighting/Synonyms, performance and scale |
| 03 - Atlas Vector Search | PDF | Modern AI concepts, vectors and search, Atlas Vector Search, use cases (semantic search, RAG) |
| 04 - Atlas Hybrid Search | PDF | Hybrid Search, combining queries, fusion algorithms (Relative Score, Reciprocal Rank) |

### Other Standalone Files

| File | Type | Content Summary |
|---|---|---|
| `MongoDB Training_webcomm教育訓練.pptx` | pptx, 181 slides | **An internally authored MongoDB DBA training compilation** (in Traditional Chinese), actually covering: basic CRUD operations, schema (normalization vs. denormalization), indexing (B-Tree, Compound Index, **the ESR rule** — Equality/Sort/Range, Blocking Sort), Replication (Primary/Secondary, Oplog, election mechanism, Read/Write Concerns, Priority/Hidden members), Sharding (Shard Key, Config Server, Key Range, Jumbo Chunk, data balancing), Ops Manager/Automation Agent (installation and setup, version upgrades, metrics collection). **This is the single most directly valuable file in this material batch for DBA certification purposes** — see the mapping document below for details. The author is an internal solutions architect (the original file includes a name, which is not repeated here to avoid listing personal information). |
| `DBA考試範圍.jpg` | jpg, read | A phone screenshot of a Google Drive folder listing, with hand-drawn red circles marking **MDB100/MDB200/MDB300/OFS400 as the core courses**, and a red-boxed note reading "**DV400作為輔助**" (DEV400 as supplementary material). **This is the user's/organization's own annotation, not an official MongoDB document**, but it's a valuable first-hand reference for "which of this material is considered DBA-core," and the classification in this document largely agrees with it. |
| `申請 MongoDB Atlas 雲端服務相關步驟.pdf` ("Steps for Signing Up for MongoDB Atlas Cloud Service") | PDF, read | A purely procedural step-by-step guide to signing up for a free MongoDB Atlas account and installing mongosh/Compass — no conceptual or exam-relevant content. |
| `monog講師.txt` ("Instructor Contact") | txt, read | A single line of text with the instructor's contact info (name and email) |

## 4. Next Steps

The classification results (A/B/C/D), the mapping to the existing 31 objectives, and
suggested source attribution can be found in
[`course-material-dba-mapping.md`](course-material-dba-mapping.md); recommendations for
expanding the question bank are in
[`question-bank-expansion-plan.md`](question-bank-expansion-plan.md).
