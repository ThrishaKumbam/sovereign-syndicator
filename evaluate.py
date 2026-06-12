"""
Evaluation Script for The Sovereign Syndicator.
Generates metrics for academic reporting, including:
- End-to-end latency benchmarks
- Compliance metrics (how often retries are needed)
- LLM-as-a-judge quality scores for the generated drafts

Output is printed to console and can be easily copied into a report.
"""

import time
import json
import os
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field

from src.pipeline import run_phase1
from src.config import validate_required_keys, LLM_MODEL, OPENAI_API_KEY

topic_list = [
    "Agentic AI systems replacing traditional SWE workflows",
    "Open source vs proprietary LLMs for computer science research"
]

# LLM-as-a-judge setup
eval_llm = ChatOpenAI(
    model=LLM_MODEL,
    api_key=OPENAI_API_KEY,
    temperature=0.0
)

class EvaluationScore(BaseModel):
    relevance_score: int = Field(description="Score 1-10 on how relevant the post is to the target audience (CS students).")
    facts_score: int = Field(description="Score 1-10 on how well it incorporates facts rather than hallucinations.")
    tone_score: int = Field(description="Score 1-10 for reading like a genuine, relatable CS Grad student.")
    overall_quality: int = Field(description="Score 1-10 overall impression of the draft.")
    critique: str = Field(description="One sentence summary of the evaluation.")

def evaluate_draft(draft_content: str, topic: str, platform: str) -> EvaluationScore:
    sys_prompt = "You are an academic evaluator grading the output of a multi-agent social media content system."
    human_prompt = f"""
Please evaluate the following {platform} draft targeting the topic: "{topic}".
The content is intended to be from the persona of a "CS Grad Student".

Draft:
{draft_content}

Provide scores from 1-10 for relevance, factual grounding, tone (CS Grad student), and overall quality.
"""
    structured_llm = eval_llm.with_structured_output(EvaluationScore)
    result = structured_llm.invoke([
        SystemMessage(content=sys_prompt),
        HumanMessage(content=human_prompt)
    ])
    return result

def run_evaluation():
    print("=" * 60)
    print("  Sovereign Syndicator — Automated Evaluation")
    print("=" * 60)

    total_latency = 0
    total_retries = 0
    eval_results = []

    for i, topic in enumerate(topic_list, 1):
        print(f"\n[{i}/{len(topic_list)}] Generating evaluating topic: '{topic}'")
        
        start_time = time.time()
        final_state = run_phase1(topic, ["linkedin", "twitter", "discord"])
        latency = time.time() - start_time
        
        retries = final_state.get("retry_count", 0)
        total_latency += latency
        total_retries += retries
        
        print(f"  -> Pipeline latency: {latency:.2f} seconds")
        print(f"  -> Retries needed: {retries}")
        
        drafts = final_state.get("drafts", {})
        for platform, draft in drafts.items():
            content = "\n".join(draft.metadata.get("thread_tweets", [])) if platform == "twitter" else draft.content
            print(f"  -> Running LLM-as-a-judge on {platform} draft...")
            
            try:
                score = evaluate_draft(content, topic, platform)
                eval_results.append({
                    "topic": topic,
                    "platform": platform,
                    "relevance": score.relevance_score,
                    "facts": score.facts_score,
                    "tone": score.tone_score,
                    "overall": score.overall_quality
                })
                print(f"     [Score: {score.overall_quality}/10] {score.critique}")
            except Exception as e:
                print(f"     [Error during evaluation]: {e}")

    # Display Metrics Summary
    print("\n" + "=" * 60)
    print("  EVALUATION SUMMARY")
    print("=" * 60)
    
    avg_latency = total_latency / len(topic_list)
    avg_relevance = sum(r["relevance"] for r in eval_results) / max(len(eval_results), 1)
    avg_facts = sum(r["facts"] for r in eval_results) / max(len(eval_results), 1)
    avg_tone = sum(r["tone"] for r in eval_results) / max(len(eval_results), 1)
    avg_overall = sum(r["overall"] for r in eval_results) / max(len(eval_results), 1)

    print(f"Total topics processed  : {len(topic_list)}")
    print(f"Total drafts generated  : {len(eval_results)}")
    print(f"Average System Latency  : {avg_latency:.2f} seconds / topic")
    print(f"Total Self-Corrections  : {total_retries} retries triggered")
    print("\nQuality Scores (Average / 10):")
    print(f"  -> Relevance Score : {avg_relevance:.1f}/10")
    print(f"  -> Factual Score   : {avg_facts:.1f}/10")
    print(f"  -> Persona Tone    : {avg_tone:.1f}/10")
    print(f"  -> Overall Quality : {avg_overall:.1f}/10")
    
    print("\nEvaluation complete!")
    
    # Write to log file
    os.makedirs("logs", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = f"logs/evaluation_{timestamp}.json"
    
    log_data = {
        "summary": {
            "total_topics": len(topic_list),
            "total_drafts": len(eval_results),
            "avg_latency": avg_latency,
            "total_retries": total_retries,
            "avg_relevance": avg_relevance,
            "avg_facts": avg_facts,
            "avg_tone": avg_tone,
            "avg_overall": avg_overall
        },
        "details": eval_results
    }
    
    with open(log_file, "w") as f:
        json.dump(log_data, f, indent=4)
        
    print(f"Metrics have been saved to: {log_file}")

if __name__ == "__main__":
    validate_required_keys()
    run_evaluation()
