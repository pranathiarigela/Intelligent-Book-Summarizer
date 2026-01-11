import torch
from transformers import BartTokenizer, BartForConditionalGeneration
import os

MODEL_PATH = os.path.join(
    os.path.dirname(__file__),
    "bart_model"
)

class BartSummarizer:
    def __init__(self):
        try:
            from transformers import BartTokenizer, BartForConditionalGeneration
            import torch

            self.device = torch.device("cpu")

            self.tokenizer = BartTokenizer.from_pretrained("facebook/bart-large-cnn")
            self.model = BartForConditionalGeneration.from_pretrained(
                "facebook/bart-large-cnn"
            ).to(self.device)

            self.model.eval()

        except Exception as e:
            print("❌ BART load failed:", e)
            self.model = None
            self.tokenizer = None
    def summarize(self, text, max_length=150, min_length=60):
        if not self.model or not self.tokenizer:
            raise RuntimeError("BART model not available")

        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=1024
        )

        summary_ids = self.model.generate(
            inputs["input_ids"],
            max_length=max_length,
            min_length=min_length,
            num_beams=4,
            early_stopping=True
        )

        return self.tokenizer.decode(
            summary_ids[0],
            skip_special_tokens=True
        )
