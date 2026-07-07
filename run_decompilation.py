from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

MODEL = "LLM4Binary/llm4decompile-1.3b-v2"
INPUT = "input.c"
OUTPUT = "output.c"
MAX_NEW_TOKENS = 2048
MODEL_CTX_LIMIT = 4096
MIN_NEW_TOKENS = 8

def load_model():
    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto"
    )
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    return tokenizer, model

def load_prompt():
    with open(INPUT, "r", encoding="utf-8") as f:
        return f.read()

def generate(model, tokenizer, prompt):
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    input_len = inputs["input_ids"].shape[1]
    print(f"[debug] prompt token length: {input_len} / {MODEL_CTX_LIMIT}")
    room = MODEL_CTX_LIMIT - input_len
    if room <= 0:
        raise ValueError(
            f"Prompt alone is {input_len} tokens, at/over the model's "
            f"{MODEL_CTX_LIMIT}-token limit. Nothing can be generated. "
            "Split the function or use a longer-context checkpoint."
        )
    max_new = min(MAX_NEW_TOKENS, room)
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new,
            min_new_tokens=MIN_NEW_TOKENS,
            do_sample=False,
            pad_token_id=tokenizer.pad_token_id,
        )
    new_tokens = outputs[0][input_len:]
    print(f"[debug] generated {new_tokens.shape[0]} new tokens: {new_tokens.tolist()[:20]}...")
    text = tokenizer.decode(new_tokens, skip_special_tokens=True)
    if not text.strip():
        print("[debug] greedy decode produced empty text, retrying with sampling...")
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=max_new,
                min_new_tokens=MIN_NEW_TOKENS,
                do_sample=True,
                temperature=0.7,
                top_p=0.95,
                pad_token_id=tokenizer.pad_token_id,
            )
        text = tokenizer.decode(outputs[0][input_len:], skip_special_tokens=True)
    return text

def save_output(text):
    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write(text)

def main():
    tokenizer, model = load_model()
    prompt = load_prompt()
    result = generate(model, tokenizer, prompt)
    print(result)
    save_output(result)

if __name__ == "__main__":
    main()

