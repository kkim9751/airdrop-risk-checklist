#!/usr/bin/env python3
"""评估空投 / 积分 / 测试网项目的风险分。无第三方依赖。

Score the risk of an airdrop, points, or testnet project. No third-party deps.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence, TextIO


QUESTION_ORDER = [
    "official_domain",
    "contract_verified",
    "tos_reviewed",
    "points_cancellable",
    "marketing_vs_tokenomics",
    "tge_changed",
    "high_dilution",
    "nft_no_utility",
    "isolated_wallet",
    "wallet_key_export_only",
    "import_main_wallet",
    "signatures_are_proof_only",
    "seed_guessing_bounty",
    "pay_to_play_offchain",
    "invite_farming",
    "isolated_account",
]


@dataclass(frozen=True)
class Question:
    id: str
    polarity: str  # protective | risk | critical
    weight: int
    text_zh: str
    text_en: str
    flag_zh: str
    flag_en: str


QUESTIONS: tuple[Question, ...] = (
    Question(
        id="official_domain",
        polarity="protective",
        weight=8,
        text_zh="你是从官方文档或已验证账号公布的域名进入的吗？（不是搜索结果、群聊或邀请链接）",
        text_en="Did you enter via the official domain published in docs or a verified account (not a search result, group chat, or invite link)?",
        flag_zh="未从可核对的官方域名进入。",
        flag_en="You did not enter via a verifiable official domain.",
    ),
    Question(
        id="contract_verified",
        polarity="protective",
        weight=8,
        text_zh="合约地址是否已对照官方文档，并在区块浏览器上打开核对？",
        text_en="Did you check contract addresses against official docs and open them on a block explorer?",
        flag_zh="合约地址未经区块浏览器与官方文档交叉核对。",
        flag_en="Contract addresses were not checked on an explorer against official docs.",
    ),
    Question(
        id="tos_reviewed",
        polarity="protective",
        weight=6,
        text_zh="你是否读过官方团队介绍、服务条款和免责声明？",
        text_en="Did you read the official team info, terms of service, and disclaimers?",
        flag_zh="尚未阅读官方团队介绍或条款。",
        flag_en="Official team info or terms have not been reviewed.",
    ),
    Question(
        id="points_cancellable",
        polarity="risk",
        weight=10,
        text_zh="官方条款是否写明积分、点数或游戏内代币「不是代币」，并且可以取消？",
        text_en="Do official terms say points or in-game tokens are not tokens and can be cancelled?",
        flag_zh="条款写明积分 / 游戏内代币不是代币，且可被取消。",
        flag_en="Terms say points or in-game tokens are not tokens and can be cancelled.",
    ),
    Question(
        id="marketing_vs_tokenomics",
        polarity="risk",
        weight=10,
        text_zh="官方经济模型是否写着没有空投，但宣传听起来像会有？",
        text_en="Do official tokenomics say there is no airdrop, while marketing implies there will be one?",
        flag_zh="官方文件写明没有空投，但宣传暗示会有。",
        flag_en="Official tokenomics say no airdrop, but marketing implies one.",
    ),
    Question(
        id="tge_changed",
        polarity="risk",
        weight=8,
        text_zh="TGE 是否已经延期，或在销售疲软后削减了解锁 / 排放？",
        text_en="Has the TGE been postponed, or was the unlock reduced after a weak sale?",
        flag_zh="TGE 已延期，或弱销售后解锁 / 排放被削减。",
        flag_en="TGE was postponed, or the unlock was reduced after a weak sale.",
    ),
    Question(
        id="high_dilution",
        polarity="risk",
        weight=6,
        text_zh="参与人数是否很多，个人份额可能被大幅稀释？",
        text_en="Are there so many participants that your allocation may be heavily diluted?",
        flag_zh="参与人数多，个人份额可能被大幅稀释。",
        flag_en="Many participants may heavily dilute individual allocations.",
    ),
    Question(
        id="nft_no_utility",
        polarity="risk",
        weight=6,
        text_zh="若涉及 NFT，官方是否写明「无实用功能 / no utility」？（无 NFT 请答 n）",
        text_en="If NFTs are involved, does the project say they have no utility? (Answer n if none.)",
        flag_zh="官方写明 NFT 没有实用功能。",
        flag_en="The project states that the NFT has no utility.",
    ),
    Question(
        id="isolated_wallet",
        polarity="protective",
        weight=10,
        text_zh="你是否使用与主账户隔离的新建钱包，而不是导入主钱包？",
        text_en="Are you using a fresh wallet isolated from your main accounts, not importing a main wallet?",
        flag_zh="未使用隔离钱包。",
        flag_en="An isolated wallet is not being used.",
    ),
    Question(
        id="wallet_key_export_only",
        polarity="risk",
        weight=6,
        text_zh="应用内钱包是否只能导出私钥、不能导出助记词？（不是这类钱包请答 n）",
        text_en="Does the in-app wallet allow key export only, with no seed phrase? (Answer n if not applicable.)",
        flag_zh="应用内钱包只能导出私钥、不能导出助记词；不要导入主钱包密钥。",
        flag_en="The in-app wallet can export a key but not a seed; never import a main-wallet key.",
    ),
    Question(
        id="import_main_wallet",
        polarity="critical",
        weight=20,
        text_zh="项目或应用是否要求你导入主钱包助记词或私钥？",
        text_en="Does the project or app ask you to import a main-wallet seed phrase or private key?",
        flag_zh="要求导入主钱包助记词或私钥。",
        flag_en="You are asked to import a main-wallet seed or private key.",
    ),
    Question(
        id="signatures_are_proof_only",
        polarity="protective",
        weight=10,
        text_zh="待签名内容是否只是所有权证明或登录消息，而不是转账、授权或看不懂的数据？",
        text_en="Is the signature request only an ownership-proof or login message, not a transfer, approval, or unreadable payload?",
        flag_zh="签名请求不是单纯的所有权证明，或你尚未逐字核对。",
        flag_en="The signature is not a plain ownership-proof message, or it has not been checked.",
    ),
    Question(
        id="seed_guessing_bounty",
        polarity="critical",
        weight=20,
        text_zh="是否存在猜测、暴力破解或输入他人私钥 / 助记词的「赏金」？",
        text_en="Is there a bounty that asks you to guess, brute-force, or enter someone else's private key or seed?",
        flag_zh="所谓赏金要求猜测或输入私钥 / 助记词。不要做。",
        flag_en="A so-called bounty asks you to guess or enter keys or seeds. Do not do this.",
    ),
    Question(
        id="pay_to_play_offchain",
        polarity="risk",
        weight=8,
        text_zh="是否要付费参加解谜或赏金，且成绩只在链下判定、难以独立复核？",
        text_en="Are you asked to pay for a puzzle or bounty that is judged off-chain and hard to verify independently?",
        flag_zh="付费解谜 / 赏金采用链下判定，结果难以独立复核。",
        flag_en="A paid puzzle or bounty is judged off-chain and is hard to verify independently.",
    ),
    Question(
        id="invite_farming",
        polarity="risk",
        weight=5,
        text_zh="项目是否主要靠邀请链接加分或返利来拉新？",
        text_en="Does the project mainly grow through invite-link points or referral rewards?",
        flag_zh="邀请链接加分 / 返利是主要拉新手段。",
        flag_en="Invite-link points or referral rewards are a primary growth mechanic.",
    ),
    Question(
        id="isolated_account",
        polarity="protective",
        weight=5,
        text_zh="你是否使用了与主账户隔离的邮箱和账号？",
        text_en="Are you using an email and account isolated from your main accounts?",
        flag_zh="未使用隔离邮箱或账号。",
        flag_en="An isolated email or account is not being used.",
    ),
)

QUESTIONS_BY_ID = {q.id: q for q in QUESTIONS}

TRUE_VALUES = {"yes", "y", "true", "t", "1", "是", "对", "有"}
FALSE_VALUES = {"no", "n", "false", "f", "0", "否", "不", "没有", "无"}

DISCLAIMER_ZH = "不构成投资建议。分数只反映你提供的答案，不能证明项目安全或危险。"
DISCLAIMER_EN = "Not investment advice. The score only reflects your answers and does not prove a project is safe or unsafe."


@dataclass
class Flag:
    question_id: str
    critical: bool
    text_zh: str
    text_en: str


@dataclass
class Result:
    score: int
    band_zh: str
    band_en: str
    red_flags: list[Flag] = field(default_factory=list)
    advice_zh: str = ""
    advice_en: str = ""
    critical: bool = False
    raw: int = 0
    max_raw: int = 0


def question_ids() -> list[str]:
    return list(QUESTION_ORDER)


def parse_bool(value: Any) -> bool:
    """把常见的是/否写法转成布尔值。"""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in TRUE_VALUES:
            return True
        if normalized in FALSE_VALUES:
            return False
        raise ValueError(f"无法解析的布尔值 / Unrecognized boolean: {value!r}")
    raise ValueError(f"无法解析的布尔值 / Unrecognized boolean: {value!r}")


def parse_simple_yaml(text: str) -> dict[str, Any]:
    """解析扁平的 key: value YAML。不支持嵌套、列表或多行量。"""
    data: dict[str, Any] = {}
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- "):
            raise ValueError(
                f"第 {line_no} 行：不支持列表。 / Line {line_no}: lists are not supported."
            )
        if ":" not in line:
            raise ValueError(
                f"第 {line_no} 行无法解析。 / Cannot parse line {line_no}: {raw_line!r}"
            )
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not key or any(ch.isspace() for ch in key):
            raise ValueError(
                f"第 {line_no} 行键名无效。 / Invalid key on line {line_no}."
            )
        if value.startswith("{") or value.startswith("["):
            raise ValueError(
                f"第 {line_no} 行：不支持嵌套结构。 / Line {line_no}: nested values are not supported."
            )
        if "#" in value and not (
            (value.startswith('"') and value.endswith('"'))
            or (value.startswith("'") and value.endswith("'"))
        ):
            value = value.split("#", 1)[0].rstrip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        data[key] = value
    return data


def normalize_answers(raw: Mapping[str, Any], *, strict: bool = True) -> dict[str, bool]:
    unknown = sorted(set(raw) - set(QUESTIONS_BY_ID))
    if unknown:
        raise ValueError(
            "未知题目 / Unknown question ids: " + ", ".join(unknown)
        )
    missing = [qid for qid in QUESTION_ORDER if qid not in raw]
    if strict and missing:
        raise ValueError(
            "缺少答案 / Missing answers: " + ", ".join(missing)
        )
    answers: dict[str, bool] = {}
    for qid in QUESTION_ORDER:
        if qid in raw:
            answers[qid] = parse_bool(raw[qid])
    return answers


def load_answers(path: str | Path, *, strict: bool = True) -> dict[str, bool]:
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8")
    suffix = file_path.suffix.lower()
    if suffix == ".json":
        loaded = json.loads(text)
    elif suffix in {".yaml", ".yml"}:
        loaded = parse_simple_yaml(text)
    else:
        stripped = text.lstrip()
        if stripped.startswith("{"):
            loaded = json.loads(text)
        else:
            loaded = parse_simple_yaml(text)
    if not isinstance(loaded, dict):
        raise ValueError("答案文件必须是键值对象。 / Answers file must be a mapping.")
    return normalize_answers(loaded, strict=strict)


def band_for_score(score: int, critical: bool) -> tuple[str, str]:
    if critical or score >= 75:
        return "很高 / 不要参与", "Very high / Do not participate"
    if score >= 50:
        return "高风险", "High risk"
    if score >= 25:
        return "中等风险", "Moderate risk"
    return "较低关注", "Lower concern"


def advice_for(score: int, critical: bool, flags: Sequence[Flag]) -> tuple[str, str]:
    if critical:
        return (
            "出现致命红旗：不要参与，不要导入密钥，也不要尝试猜测他人私钥或助记词。",
            "A critical red flag is present: do not participate, do not import keys, and never try to guess someone else's key or seed.",
        )
    if score >= 75:
        return (
            "风险很高。在官方来源、条款和签名内容都核清之前，不要付款或授权。",
            "Risk is very high. Do not pay or approve anything until official sources, terms, and signatures are clear.",
        )
    if score >= 50:
        return (
            "把代币回报预期降到零，再决定时间、Gas 和付费是否还值得。优先核对条款和签名。",
            "Assume you may receive no token reward, then decide if the time, gas, or fees are still worth it. Recheck terms and signatures first.",
        )
    if score >= 25 or flags:
        return (
            "仍有需要盯住的风险。使用隔离钱包，签名前逐字阅读请求。",
            "There are still risks to watch. Use an isolated wallet and read every signature request.",
        )
    return (
        "已核对的项目较少，但仍须使用隔离账户，并在每次签名前复查。低分不等于安全。",
        "Fewer issues were flagged, but still use isolated accounts and recheck every signature. A low score does not mean the project is safe.",
    )


def score_answers(answers: Mapping[str, bool]) -> Result:
    raw = 0
    max_raw = 0
    flags: list[Flag] = []
    critical = False

    for question in QUESTIONS:
        if question.id not in answers:
            continue
        value = answers[question.id]
        if question.polarity == "critical":
            if value:
                critical = True
                flags.append(
                    Flag(
                        question_id=question.id,
                        critical=True,
                        text_zh=question.flag_zh,
                        text_en=question.flag_en,
                    )
                )
            continue
        max_raw += question.weight
        triggered = (question.polarity == "protective" and not value) or (
            question.polarity == "risk" and value
        )
        if triggered:
            raw += question.weight
            flags.append(
                Flag(
                    question_id=question.id,
                    critical=False,
                    text_zh=question.flag_zh,
                    text_en=question.flag_en,
                )
            )

    score = 0 if max_raw == 0 else int(round(100 * raw / max_raw))
    if critical:
        score = 100
    band_zh, band_en = band_for_score(score, critical)
    advice_zh, advice_en = advice_for(score, critical, flags)
    return Result(
        score=score,
        band_zh=band_zh,
        band_en=band_en,
        red_flags=flags,
        advice_zh=advice_zh,
        advice_en=advice_en,
        critical=critical,
        raw=raw,
        max_raw=max_raw,
    )


def format_report(result: Result) -> str:
    lines = [
        "评估结果 / Assessment",
        f"风险分 / Risk score: {result.score}/100  ({result.band_zh} / {result.band_en})",
        "",
        "红旗 / Red flags:",
    ]
    if not result.red_flags:
        lines.append("- 无。/ None.")
    else:
        for flag in result.red_flags:
            prefix = "致命 / Critical: " if flag.critical else ""
            lines.append(f"- {prefix}{flag.text_zh}")
            lines.append(f"  {flag.text_en}")
    lines.extend(
        [
            "",
            "建议 / Advice:",
            result.advice_zh,
            result.advice_en,
            "",
            "提醒：使用隔离邮箱和钱包；不要把主钱包密钥导入只能导出私钥的应用。",
            "Reminder: use an isolated email and wallet; never import a main-wallet key into an app that can only export a private key.",
            "",
            DISCLAIMER_ZH,
            DISCLAIMER_EN,
        ]
    )
    return "\n".join(lines) + "\n"


def _prompt_bool(question: Question, index: int, total: int, stream_in: TextIO, stream_out: TextIO) -> bool:
    stream_out.write(f"[{index}/{total}] {question.text_zh}\n")
    stream_out.write(f"{question.text_en}\n")
    stream_out.write("是/否  y/n: ")
    stream_out.flush()
    while True:
        line = stream_in.readline()
        if line == "":
            raise EOFError("输入结束，尚未完成本题。 / Input ended before this question was answered.")
        try:
            return parse_bool(line)
        except ValueError:
            stream_out.write("请输入 y/n 或 是/否。 / Please enter y/n or 是/否: ")
            stream_out.flush()


def ask_interactive(
    questions: Iterable[Question] | None = None,
    stream_in: TextIO | None = None,
    stream_out: TextIO | None = None,
) -> dict[str, bool]:
    items = list(questions) if questions is not None else list(QUESTIONS)
    stdin = stream_in if stream_in is not None else sys.stdin
    stdout = stream_out if stream_out is not None else sys.stdout
    answers: dict[str, bool] = {}
    total = len(items)
    for index, question in enumerate(items, start=1):
        answers[question.id] = _prompt_bool(question, index, total, stdin, stdout)
    return answers


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="评估空投 / 积分 / 测试网项目风险。Score airdrop, points, or testnet project risk."
    )
    parser.add_argument(
        "--answers",
        "-a",
        metavar="FILE",
        help="YAML 或 JSON 答案文件。YAML or JSON answers file.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.answers:
            answers = load_answers(args.answers)
        else:
            if sys.stdin.isatty():
                print("逐题回答是/否。必要时可改用 --answers 文件。")
                print("Answer yes or no for each question, or pass --answers FILE.\n")
            answers = ask_interactive()
        result = score_answers(answers)
        sys.stdout.write(format_report(result))
        return 0
    except (OSError, ValueError, json.JSONDecodeError, EOFError) as exc:
        sys.stderr.write(f"错误 / Error: {exc}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
