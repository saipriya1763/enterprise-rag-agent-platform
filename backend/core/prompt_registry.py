from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class PromptSpec:
    prompt_id: str
    version: str
    system_prompt: str
    user_template: str


class PromptRegistry:
    def __init__(self, prompts_dir: Path) -> None:
        self.prompts_dir = prompts_dir

    def load(self, prompt_id: str, version: str = "v1") -> PromptSpec:
        path = self.prompts_dir / f"{prompt_id}.{version}.json"
        if not path.exists():
            raise FileNotFoundError(f"Prompt not found: {path}")
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return PromptSpec(
            prompt_id=data["prompt_id"],
            version=data["version"],
            system_prompt=data["system_prompt"],
            user_template=data["user_template"],
        )
