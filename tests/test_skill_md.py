"""SKILL.md 触发信号守护（2026-12-16 实测回归）。

背景：宿主把技能以「name: description」的形式列进模型上下文，模型据此刻决定是否加载技能。
ZCode 的技能列表只保留 description 折叠后的前 250 个字符（主会话与子代理实测一致），
第 250 字符之后的内容在模型选择工具时读不到。v0.2.0–v0.2.1 把"优先于其它搜索工具"
"再搜一遍"等触发句写在第 251 字符之后，实测对触发不起作用（20 题事实查证只命中 4 题）。
另：Agent Skills 规范规定 description 上限 1024 字符，超限宿主会拒载整个技能（ZCode 实测
1074 字符被拒，不报错）。
"""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL_MD = REPO / "skills" / "ds-search" / "SKILL.md"
LISTING_WINDOW = 250  # ZCode 技能列表可见字符数（折叠后，实测）
SPEC_MAX = 1024       # Agent Skills 规范上限（agentskills.io/specification）
BLOCK_SCALARS = (">-", ">", "|-", "|", ">+")


def _folded_description() -> str:
    """按宿主的做法读出 description：折叠块标量的单个换行折成一个空格。"""
    text = SKILL_MD.read_text(encoding="utf-8")
    _lead, fm, _body = text.split("---", 2)
    lines = fm.splitlines()
    idx = next(i for i, line in enumerate(lines) if line.startswith("description:"))
    head = lines[idx][len("description:"):].strip()
    if head not in BLOCK_SCALARS:
        return head.strip("\"'")
    block = []
    for line in lines[idx + 1:]:
        if not line.strip():
            break
        block.append(line.strip())
    return " ".join(block)


class SkillDescriptionTests(unittest.TestCase):
    def setUp(self):
        self.desc = _folded_description()

    def test_within_spec_limit(self):
        self.assertLessEqual(
            len(self.desc), SPEC_MAX,
            f"description 共 {len(self.desc)} 字符，超过规范上限 {SPEC_MAX}，宿主会拒载整个技能")

    def test_trigger_hooks_inside_listing_window(self):
        """触发句必须完整落在技能列表的可见范围内，否则模型选工具时读不到。"""
        for phrase in ("优先本技能", "再搜一遍", "训练数据可能过时", "搜一下"):
            self.assertIn(phrase, self.desc, f"description 缺触发句「{phrase}」")
            end = self.desc.index(phrase) + len(phrase)
            self.assertLessEqual(
                end, LISTING_WINDOW,
                f"触发句「{phrase}」结束于第 {end} 字符，超出技能列表可见范围 {LISTING_WINDOW}")

    def test_english_clause_complete_inside_listing_window(self):
        """英文第一分句要完整可见——被截成半句时对英文提问不起作用。"""
        start = self.desc.index("Web search")
        end = min(self.desc.index(";", start), self.desc.index(".", start)) + 1
        self.assertLessEqual(
            end, LISTING_WINDOW,
            f"英文触发分句结束于第 {end} 字符，超出技能列表可见范围 {LISTING_WINDOW}")

    def test_name_matches_directory(self):
        text = SKILL_MD.read_text(encoding="utf-8")
        self.assertIn("\nname: ds-search\n", text)


if __name__ == "__main__":
    unittest.main()
