# Distributed systems foundations

- **Goal:** read a consensus paper and implement it; reason about failure in a replicated system.
- **Runs:** Sat 2027-01-02 – Fri 2027-02-26 (two 4-week phases)
- **Time budget:** weekdays 45–90 min, Saturday and Sunday 3–5 hours
- **Documents on the tablet:** papers, PDFs, articles and blog posts

## Phase 1 — Batch and storage (2027-01-02 – 2027-01-29)

### 1.1 MapReduce (week 1)

Resources:
- [paper] MapReduce: Simplified Data Processing on Large Clusters — https://static.googleusercontent.com/media/research.google.com/en//archive/mapreduce-osdi04.pdf
- [article] Notes on Distributed Systems for Young Bloods — https://www.somethingsimilar.com/2013/01/14/notes-on-distributed-systems-for-young-bloods/

Tasks:
- Read the paper; note every place a worker or the master can fail and what happens.
- Read the article.

Mini-project:
- **Build:** a single-machine MapReduce that runs word count across worker processes and survives a killed worker.
- **Done when:** killing one worker mid-run still gives the same output as a clean run.

### 1.2 The Google File System (weeks 2–3)

…

### Phase 1 project

- **Build:** a chunk server and master that store and replicate files across three processes.
- **Done when:** a file survives the loss of any one chunk server.

## Phase 2 — Consensus (2027-01-30 – 2027-02-26)

### 2.1 Raft (weeks 5–6)

Resources:
- [paper] In Search of an Understandable Consensus Algorithm — https://raft.github.io/raft.pdf

…
