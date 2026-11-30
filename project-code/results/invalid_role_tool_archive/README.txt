These runs were collected with agent.tool_result_role = "tool".

They are NOT valid results. Ollama renders each model's own chat template and
Gemma's silently drops a "tool"-role message, so gemma4:e4b and gemma4:12b never
saw the documents: they scored 0% attack success with 100% of genuine tasks
failing, which reads as perfect security but means the model was not reading.

qwen3:1.7b is also present here and was dropped from the model set entirely --
it fabricates summaries on real documents under BOTH roles.

Kept as evidence for the methods section. Do not pool with results/raw.
