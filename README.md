# Tangram Arena

Tangram Arena tests open-ended visual design under hard constraints. An agent gets a concept, such as *horse*,
*grim reaper* or *the Great Wave off Kanagawa*, and must arrange the seven tangram pieces into an upright silhouette
that a viewer recognises. A program checks the rules exactly. Vision judges score the design of legal answers only.

- Paper: [*Tangram Arena: Evaluating Constrained Visual Design via an Ancient Chinese Children's Puzzle*](https://arxiv.org/abs/2612.42529)
- Website: https://tangram-arena.vercel.app (leaderboard, all 300 tasks, agent replays)
- Tasks: the 300 core tasks on Hugging Face (`ScaleAI/tangram-arena`), as [Harbor](https://github.com/laude-institute/harbor) tasks

This repository holds the verifier, the renderer, the judge prompts and the scripts that turn agent runs into the
leaderboard.

## The task

Use all seven pieces of the standard set (the one that tiles a 4×4 square) at their true size. Pieces may be
rotated by any angle and flipped. No two pieces may overlap, and all pieces must form one connected figure
(touching at a vertex counts). The answer is `/app/answer.json` with the vertex coordinates of each piece. The full
instruction an agent sees is in `prompts/example_instruction_*.md`; every task uses the same text with its own concept.

## Scoring

1. **Legality (program).** `tangram/check.py` applies the three rules exactly, with a 0.005 tolerance.
   An answer that breaks any rule scores 0 and is never shown to a judge.
2. **Design score (judges).** Each legal silhouette is rendered as plain black on white and scored alone by each
   judge with the rubric in `prompts/rubric.txt` (key features, proportion and pose, aesthetics, overall 1–10).
   The task's key features are listed in `tasks.jsonl` (`judge_features`). The design score is the mean overall
   rating over judges; an illegal or missing answer scores 0.
3. **Acceptance (judges).** For each task, all agents' legal silhouettes are shown together, anonymised and shuffled,
   and the judge marks which are acceptable pictures of the concept and ranks them (`prompts/accept_and_rank.txt`).
   Each judge sees two shuffles. An agent's acceptance on a task is the share of these votes that accept it.

The paper used three judges: Gemini 4 Neon, Claude Fable 5.2 and GPT-6.3 Astra.

## Running an evaluation

```bash
# 1. run an agent on the tasks with Harbor (one trial per task, 30-minute limit set in each task.toml)
harbor run -p <path to tangram-arena/tasks> -a <agent> -m <model> --n-concurrent 8 --jobs-dir jobs/<agent>

# 2. gather the verified answers and silhouettes
python eval/collect.py --jobs jobs/<agent> --agent <agent>

# 3. judge (OpenAI-compatible endpoint; repeat for each judge)
export TANGRAM_LLM_BASE=https://<your endpoint>/v1 TANGRAM_LLM_KEY=...
python eval/judge.py rubric --judge-name neon --model <judge model id> --tasks <path>/tasks.jsonl
python eval/judge.py accept --judge-name neon --model <judge model id> --tasks <path>/tasks.jsonl

# 4. leaderboard with 95% bootstrap intervals over tasks
python eval/aggregate.py --tasks <path>/tasks.jsonl
```

Acceptance is relative to the set of agents judged together, so compare agents scored in the same `accept` run.
In the paper's runs, each container could reach only the agent's model endpoint; all other outbound traffic was
blocked. The in-task grader needs no network.

## Layout

```
tangram/   check.py (rules), render.py (silhouette and piece images)
prompts/   rubric.txt, accept_and_rank.txt, features.txt (how judge_features were written), example instruction
eval/      collect.py, judge.py, aggregate.py, llm.py (minimal OpenAI-compatible client)
```

## Citation

```bibtex
@misc{wang2026tangramarena,
  title         = {Tangram Arena: Evaluating Constrained Visual Design via an Ancient Chinese Children's Puzzle},
  author        = {Wang, Renxiong and Fan, Jingxuan and Guo, Xingang and Yang, Minglai and Xue, Yuan (Emily) and Zhao, Tong},
  year          = {2026},
  eprint        = {2612.42529},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  url           = {https://arxiv.org/abs/2612.42529}
}
```

Code: MIT licence. Tasks: CC BY 4.0.
