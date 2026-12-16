---
name: ig-handle-verifier
description: >
  Verify and correct Instagram handles in lead/prospect spreadsheets using web search.
  Use this skill whenever the user has a spreadsheet (.xlsx, .csv) containing Instagram handles
  that need to be verified, corrected, or enriched — especially for artist, musician, influencer,
  or creator leads. Also trigger when the user says handles are "wrong", "fake", "broken",
  or asks to "qualify leads" or "fix Instagram" in a spreadsheet context.
  Does NOT require Firecrawl or any paid scraping API — uses only WebSearch.
---

# Instagram Handle Verifier

Verify and correct Instagram handles in lead spreadsheets by web-searching each artist individually, then compiling a clean output file with only verified leads.

## Why this matters

Lead spreadsheets — especially AI-generated ones — frequently contain fabricated Instagram handles that follow obvious patterns (`artistname_music`, `artistname_music_fr`, `artistname_officiel`). These are almost never real. This skill replaces them with verified handles found via web search.

## Workflow

### Step 1: Read and analyze the spreadsheet

```python
import openpyxl
wb = openpyxl.load_workbook(INPUT_PATH)
ws = wb.active
```

Identify these columns (names may vary):
- **Name column** — the artist/lead name
- **Instagram column** — the current handle (likely wrong)
- **Lead source column** — where the lead came from (Spotify playlist, blog, etc.)

Print a quick diagnostic:
- Total lead count
- Sample of 10 handles — check for auto-generated patterns like `_music`, `_music_fr`, `_officiel`, `_official`
- If >50% follow a pattern, warn the user that most are likely fabricated

### Step 2: Build search batches

Group leads into batches of **25** (this is the sweet spot — larger batches cause agents to hit rate limits or time out, smaller batches waste parallelism).

For each lead, prepare a search context string:
```
ARTIST_NAME | CURRENT_HANDLE | LEAD_SOURCE | GENRE_CONTEXT
```

The lead source and genre context help agents write better search queries. For example, knowing an artist came from "Spotify Rap FR" tells the agent to search for "ARTIST rappeur français instagram" rather than just "ARTIST instagram".

### Step 3: Launch parallel verification agents

Spawn one Agent per batch (typically 7-9 agents for ~200 leads). All agents launch in the **same message** so they run concurrently.

**Agent prompt template** — copy this exactly, filling in the artist list:

```
You are verifying Instagram handles for artists/creators. For each artist below,
find their REAL Instagram handle using web searches.

SEARCH STRATEGY (in order of reliability):
1. Search: "ARTIST_NAME instagram" — look for instagram.com links in results
2. Search: "ARTIST_NAME GENRE_CONTEXT instagram" (e.g., "ARTIST_NAME rappeuse française instagram")
3. Search: "ARTIST_NAME official site" — artist websites often link their real IG
4. If the artist has a unique name, try: "ARTIST_NAME site:instagram.com"

RULES:
- The current handles are almost certainly FAKE. Do not trust them.
- Only return a handle if you found it on a credible source (news article, music blog,
  official site, verified social link, or instagram.com URL in search results)
- If you find multiple possible accounts, pick the one that matches the artist's genre/location
- If you cannot confidently verify a handle, mark it NOT_FOUND
- Do NOT guess or fabricate handles

Return results as a simple pipe-delimited list, one per line:
ARTIST_NAME|VERIFIED_HANDLE  or  ARTIST_NAME|NOT_FOUND

Artists to verify:
[INSERT NUMBERED LIST HERE — format: "1. ARTIST_NAME | current_handle | lead_source"]
```

Set `run_in_background: true` on all agents.

### Step 4: Compile results

As agents complete, parse their results. Build a Python dictionary mapping artist names to verified handles. Then run the compilation script:

```python
import openpyxl

wb = openpyxl.load_workbook(INPUT_PATH)
ws = wb.active

# Map of artist_name -> verified_handle (from agent results)
verified = { ... }

# Update verified handles, collect rows to remove
rows_to_remove = []
for row_idx in range(2, ws.max_row + 1):
    name = ws.cell(row=row_idx, column=NAME_COL).value
    if name in verified:
        ws.cell(row=row_idx, column=IG_COL).value = verified[name]
    else:
        rows_to_remove.append(row_idx)

# Remove NOT_FOUND rows bottom-to-top (preserves indices)
for row_idx in sorted(rows_to_remove, reverse=True):
    ws.delete_rows(row_idx)

# Save
output_path = INPUT_PATH.replace('.xlsx', '_VERIFIED.xlsx')
wb.save(output_path)
```

### Step 5: Report

Print a summary table:

| Metric | Count |
|---|---|
| Original leads | X |
| Verified handles | Y |
| Removed (no IG found) | Z |

Then show a sample of corrected handles (old → new) so the user can spot-check.
List all removed artists so the user knows who was dropped.

## Important details

- **Never deploy without the user seeing results first.** Always show the summary + sample before considering the job done.
- **Batch size of 25 is non-negotiable.** At 30+ artists per agent, web search rate limits become a real problem. At <20, you're under-utilizing parallelism.
- **Lead source context matters.** An artist from "Spotify Rap FR" should be searched as a French rapper. An artist from "Mouv'" (Radio France) is likely French urban music. Pass this context to agents — it dramatically improves search accuracy.
- **Preserve all other columns.** Only modify the Instagram handle column. All other data (email, phone, notes, status, lead source, etc.) stays untouched.
- **Output file naming.** Save as `ORIGINALNAME_VERIFIED.xlsx` in the same directory as the input file.

## Common pitfalls

1. **Don't trust handles that match auto-generated patterns** — even if a few happen to be real (like `artistname013` or `artistname23`), the agents should verify them independently rather than assuming.
2. **Watch for name collisions** — one-word or common names (e.g. "Echo", "Kai", "Sol") need genre/location context to find the right person. The lead source column is critical here.
3. **Some artists share accounts** — duos or collabs may have a joint handle (e.g., two artists sharing a handle like `@artista_artistb`). The agent should note this.
4. **Belgian vs French artists** — some Spotify FR playlists include Belgian rappers. That's fine — verify them the same way.
