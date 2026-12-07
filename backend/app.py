 File "/home/ec2-user/testaigoogleapi/backend/app.py", line 349
    if cache_key in ANSWER_CACHE:
    ^
IndentationError: expected an indented block
[1]+  Exit 1                  nohup python3 app.py > /tmp/output.log 2>&1
search_query = f"{last_q} {clean_q}".strip()
focused_context = get_matching_blocks(full_context, search_query)
async def event_stream():
if cache_key in ANSWER_CACHE:
print(f"[CACHE HIT] {time.time() - start_time:.3f}s")
yield f"data: {json.dumps({'chunk': ANSWER_CACHE[cache_key], 'done': True})}\n\n"
return
buffer = ""
raw_chunks = []
formatted_lines = []
try:
async for chunk in chain.astream({
"context": focused_context or "No matching local Kadirur records found.",
"history": history_text,
"question": clean_q
}):
token = extract_text(chunk)
if not token:
continue
raw_chunks.append(token)
buffer += token
while "\n" in buffer:
line, buffer = buffer.split("\n", 1)
if line.strip() == "---":
formatted_lines.append("---")
yield f"data: {json.dumps({'chunk': '---\n'})}\n\n"
else:
fmt = format_as_vertical_list(line)
if fmt:
formatted_lines.append(fmt)
yield f"data: {json.dumps({'chunk': fmt + '\n'})}\n\n"
if buffer.strip():
fmt = "---" if buffer.strip() == "---" else format_as_vertical_list(buffer)
if fmt:
formatted_lines.append(fmt)
yield f"data: {json.dumps({'chunk': fmt})}\n\n"
raw_full_text = "".join(raw_chunks).strip()
answer_text = "\n".join(formatted_lines).strip()
if not raw_full_text and focused_context:
eng_formatted = format_as_vertical_list(focused_context)
mal_resp = await mal_chain.ainvoke({"text": eng_formatted})
mal_raw = extract_text(mal_resp)
answer_text = f"{eng_formatted}\n---\n{format_as_vertical_list(mal_raw)}" if mal_raw else eng_formatted
yield f"data: {json.dumps({'replace': answer_text})}\n\n"
elif raw_full_text and "---" not in raw_full_text:
mal_resp = await mal_chain.ainvoke({"text": answer_text})
mal_raw = extract_text(mal_resp)
if mal_raw:
mal_part = f"\n---\n{format_as_vertical_list(mal_raw)}"
answer_text += mal_part
yield f"data: {json.dumps({'chunk': mal_part})}\n\n"
matched_urls = get_matching_urls(focused_context, search_query)
missing_urls = [u for u in matched_urls if u not in answer_text]
if missing_urls:
url_block = "\n" + "\n".join(f"  {u}" for u in missing_urls)
if "---" in answer_text:
eng, mal = answer_text.split("---", 1)
answer_text = f"{eng.strip()}{url_block}\n---\n{mal.strip()}{url_block}"
else:
answer_text += url_block
yield f"data: {json.dumps({'replace': answer_text})}\n\n"
if answer_text:
if len(ANSWER_CACHE) >= 200:
ANSWER_CACHE.pop(next(iter(ANSWER_CACHE)))
ANSWER_CACHE[cache_key] = answer_text
print(f"[GEMINI DONE] {time.time() - start_time:.2f}s")
yield f"data: {json.dumps({'done': True})}\n\n"
except Exception as e:
print(f"[ERROR] {time.time() - start_time:.2f}s -> {e}")
yield f"data: {json.dumps({'error': str(e)})}\n\n"
return StreamingResponse(event_stream(), media_type="text/event-stream")
if name == "main":
import uvicorn
uvicorn.run(app, host="0.0.0.0", port=8000)