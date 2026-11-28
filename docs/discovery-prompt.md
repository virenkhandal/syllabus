# Discovery prompt

Give this to your research agent (GrokBot, or any agent that can search the web, GitHub and arXiv). Fill in the three bracketed parts. Save its answer as `bucket/resources.md`.

```
I want to learn [TOPIC] to the level of [GOAL: what I should be able to do at the end].
My background: [WHAT I ALREADY KNOW].

Find the best material for this. Search:
- arXiv and conference proceedings for the papers a practitioner is expected to know
- GitHub for the reference implementations and the repos worth reading or running
- the web for articles, blog posts, course notes, talks and books

For every resource give:
- title, author or organisation, year
- a direct URL (for papers, the PDF URL)
- type: paper | article | blog | book | repo | video | docs | course
- one sentence on what it teaches
- what you need to know before it
- rough time to get through it

Also list 5–10 hands-on projects that would prove the material has sunk in, each
with what to build and how to tell it is done.

Prefer primary sources and material that is still current. Leave out anything you
could not open. Do not order the list or build a schedule; that happens later.
Answer in Markdown.
```

The last instruction matters: discovery and curriculum design are separate steps. The research agent casts a wide net; Claude decides what makes the cut and in what order.
