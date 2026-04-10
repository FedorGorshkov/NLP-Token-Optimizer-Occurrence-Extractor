# Built-in modules
import builtins
from datetime import datetime
from typing import *
import json

original_print = builtins.print
def print_with_time(*args, **kwargs):
    original_print(f"[{datetime.now().strftime('%H:%M:%S')}]", *args, **kwargs)
builtins.print = print_with_time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings
import src.module

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def run_cmd_logic():
    print(f"CMD mode started. Haystack size: {len(settings.HAYSTACK)}; Needles count: {len(settings.NEEDLES)}")
    with open(settings.OUTPUT_FILE, "w") as f:
        if settings.IGNORE_MOST_SPECIFIC:
            for needle in settings.NEEDLES:
                f.write(str(src.module.find_all_occurs(settings.HAYSTACK, needle)) + '\n')
        else:
            for needle in settings.NEEDLES:
                f.write(str(src.module.get_most_specific_tokens(settings.HAYSTACK, settings.nlp(needle))) + '\n')
    print(f"Done, check file {settings.OUTPUT_FILE} for results.")


async def parse_request(request: Request) -> Tuple[str, str, bool, Optional[List[str]], bool]:
    """Extract params from request"""

    def parse_bool(val: Any, default: bool) -> bool:
        if val is None:
            return default
        return val in ["true", "True", "1", 1]

    haystack, needle, fixed_ners, include_ner_types, lemmatize = None, None, True, None, True
    content_type = request.headers.get("Content-Type")
    if content_type is None:
        haystack = request.query_params.get("haystack")
        needle = request.query_params.get("needle")
        fixed_ners = parse_bool(request.query_params.get("fixed_ners"), default=fixed_ners)
        include_ner_types = request.query_params.get("include_ner_types")
        lemmatize = parse_bool(request.query_params.get("lemmatize"), default=lemmatize)
    else:
        if content_type.startswith("multipart/form-data") or \
                content_type.startswith('application/x-www-form-urlencoded'):
            form_data = await request.form()
            haystack = form_data.get("haystack")
            needle = form_data.get("needle")
            fixed_ners = parse_bool(form_data.get("fixed_ners"), default=fixed_ners)
            include_ner_types = form_data.get("include_ner_types")
            lemmatize = parse_bool(form_data.get("lemmatize"), default=lemmatize)
        elif content_type.startswith("application/json"):
            body = json.loads(await request.body())
            haystack = body.get("haystack")
            needle = body.get("needle")
            fixed_ners = parse_bool(body.get("fixed_ners"), default=fixed_ners)
            include_ner_types = body.get("include_ner_types")
            lemmatize = parse_bool(body.get("lemmatize"), default=lemmatize)
        else:
            body = (await request.body()).decode("utf-8")
            for param in body.split("&"):
                key, _, value = param.partition("=")
                match key:
                    case "haystack":
                        haystack = value
                    case "needle":
                        needle = value
                    case "fixed_ners":
                        fixed_ners = parse_bool(value, default=fixed_ners)
                    case "include_ner_types":
                        include_ner_types = value
                    case "lemmatize":
                        lemmatize = parse_bool(value, default=lemmatize)
    return haystack, needle, fixed_ners, include_ner_types, lemmatize


@app.post("/find_all_occurs")
async def find_all_occurs(request: Request):
    try:
        haystack, needle, _, _, lemmatize = await parse_request(request)
        res = src.module.find_all_occurs(haystack, needle, lemmatize=lemmatize)
        return JSONResponse(content={"Status": "success", "Result": res}, status_code=200)
    except Exception as e:
        return JSONResponse(content={"Status": "error", "Result": str(e)}, status_code=400)
@app.post("/get_most_specific_tokens")
async def get_most_specific_tokens(request: Request):
    try:
        haystack, needle, fixed_ners, include_ner_types, _ = await parse_request(request)
        print(haystack, needle, fixed_ners, include_ner_types)
        res = src.module.get_most_specific_tokens(haystack, settings.nlp(needle), fixed_ners=fixed_ners, include_ner_types=include_ner_types)
        assert isinstance(res, list)
        if len(res) > 0:
            assert hasattr(res[0], "text")
        return JSONResponse(content={"Status": "success", "Result": [r.text for r in res]}, status_code=200)
    except Exception as e:
        return JSONResponse(content={"Status": "error", "Result": str(e)}, status_code=400)
