import json, rag

tests = json.load(open("eval_set.json"))
correct, secs = 0, 0.0
for t in tests:
    r = rag.ask(t["question"])
    secs += r["seconds"]
    ok = r["not_found"] if t.get("not_found") else (
        not r["not_found"] and t["expected"].lower() in r["answer"].lower())
    correct += ok
    print("PASS" if ok else "FAIL", "-", t["question"])
out = {"correct": correct, "total": len(tests),
       "accuracy": round(100 * correct / len(tests)),
       "avg_seconds": round(secs / len(tests), 1)}
json.dump(out, open("eval_results.json", "w"))
print(out)
