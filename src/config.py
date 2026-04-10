import os
import sys
import spacy
import argparse


class Config:
    def __init__(self):
        self.MODE = os.environ.get("MODE", "cmd").lower()
        self.APP_PORT = int(os.environ.get("APP_PORT", 8000))
        self.MODEL_NAME = "ru_core_news_lg"
        self.CHUNK_SIZE = 100_000
        self.WINDOW_SIZE_MULTIPLIER = 3
        self.HAYSTACK = ""
        self.NEEDLES = []

        self.SOURCE_FILE = "examples/haystack.txt"
        self.TARGETS_FILE = "examples/needles.txt"
        self.OUTPUT_FILE = "output.txt"
        self.IGNORE_MOST_SPECIFIC = False

        # Храним саму модель в приватной переменной
        self._nlp = None

    def load_all(self, parse_args=False):
        if parse_args:
            self._parse_args()
            self._load_files()
        self._load_spacy()
        return self

    def _parse_args(self):
        parser = argparse.ArgumentParser(description="NLP Filter for LLM")
        parser.add_argument("--source", default=self.SOURCE_FILE)
        parser.add_argument("--targets", default=self.TARGETS_FILE)
        parser.add_argument("--model", default=self.MODEL_NAME, help="SpaCy model name")
        parser.add_argument("--occurs", default=False,
                            help="If True, returns result of calling 'find_all_occurs', not 'get_most_specific_tokens'")
        parser.add_argument("--outfile", default="output.txt", help="File to save results to")
        args, _ = parser.parse_known_args()
        self.SOURCE_FILE = args.source
        self.TARGETS_FILE = args.targets
        self.MODEL_NAME = args.model
        self.IGNORE_MOST_SPECIFIC = args.occurs
        self.OUTPUT_FILE = args.outfile

    def _load_files(self):
        if os.path.exists(self.SOURCE_FILE):
            with open(self.SOURCE_FILE, "r", encoding="utf-8-sig") as f:
                self.HAYSTACK = f.read()
        if os.path.exists(self.TARGETS_FILE):
            with open(self.TARGETS_FILE, "r", encoding="utf-8-sig") as f:
                self.NEEDLES = [needle for needle in f.read().splitlines() if needle]

    def _load_spacy(self):
        try:
            self._nlp = spacy.load(self.MODEL_NAME)
        except OSError:
            import subprocess
            subprocess.check_call([sys.executable, "-m", "spacy", "download", self.MODEL_NAME])
            self._nlp = spacy.load(self.MODEL_NAME)

    @property
    def nlp(self):
        if self._nlp is None:
            self._load_spacy()
        return self._nlp

settings = Config()
