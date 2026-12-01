from __future__ import annotations

import asyncio

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import BufferedInputFile, Message

from app.cards import render_result_card
from app.checker import UsernameChecker
from app.generator import UsernameGenerator
from app.market import estimate_market_value, score_out_of_ten
from app.models import Availability, CheckResult
from app.scoring import score_username
from app.storage import Storage


CATEGORIES = {"premium", "brandable", "dictionary", "numeric", "mixed", "pattern"}
STATUS_LABELS = {
    Availability.AVAILABLE: "свободен",
    Availability.OCCUPIED: "занят",
    Availability.COLLECTIBLE: "продаётся на Fragment",
    Availability.INVALID: "некорректный",
    Availability.ERROR: "ошибка проверки",
}


def format_result(result: CheckResult, compact: bool = False) -> str:
    header = f"@{result.username} — {STATUS_LABELS[result.availability]}"
    if compact:
        return f"{header} / {score_out_of_ten(result.score.total):.1f}/10 / {result.score.category}"
    score = result.score
    detail = f"\n{result.detail}" if result.detail else ""
    return (
        f"{header}\n\n"
        f"Оценка привлекательности: {score_out_of_ten(score.total):.1f}/10\n"
        f"Категория: {score.category}\n"
        f"Редкость: {score_out_of_ten(score.rarity):.1f}/10\n"
        f"Краткость: {score_out_of_ten(score.brevity):.1f}/10\n"
        f"Запоминаемость: {score_out_of_ten(score.memorability):.1f}/10\n"
        f"Коммерческий потенциал: {score_out_of_ten(score.commercial):.1f}/10\n"
        f"Словарная ценность: {score_out_of_ten(score.dictionary_value):.1f}/10\n"
        f"Визуальная привлекательность: {score_out_of_ten(score.visual):.1f}/10{detail}"
    )


def result_caption(result: CheckResult) -> str:
    estimate = estimate_market_value(result.username, result.score)
    return (
        f"@{result.username} / {score_out_of_ten(result.score.total):.1f}/10\n"
        f"{STATUS_LABELS[result.availability]} / {result.score.category}\n"
        f"Ориентир: {estimate.display} / уверенность: {estimate.confidence}"
    )


def build_dispatcher(
    checker: UsernameChecker,
    generator: UsernameGenerator,
    storage: Storage,
    max_hunt_count: int,
    allowed_user_ids: frozenset[int],
    passive_hunt_enabled: bool,
    passive_hunt_interval_seconds: int,
    passive_hunt_batch_size: int,
    passive_hunt_daily_limit: int,
    passive_hunt_min_score: int,
) -> Dispatcher:
    router = Router()

    async def require_access(message: Message) -> bool:
        user_id = message.from_user.id if message.from_user else None
        if allowed_user_ids and user_id not in allowed_user_ids:
            await message.answer("Доступ к боту ограничен.")
            return False
        return True

    @router.message(CommandStart())
    async def start(message: Message) -> None:
        if not await require_access(message):
            return
        await message.answer(
            "Username Hunter\n\n"
            "/check name — проверить username\n"
            "/hunt premium 10 — найти перспективные свободные варианты\n"
            "/top — лучшие найденные варианты\n\n"
            "/stats — общая аналитика\n"
            "/history — все находки\n"
            "/passive — статус фонового поиска\n\n"
            "Категории: premium, brandable, dictionary, numeric, mixed, pattern."
        )

    @router.message(Command("check"))
    async def check_command(message: Message, command: CommandObject) -> None:
        if not await require_access(message):
            return
        if not command.args:
            await message.answer("Формат: /check username")
            return
        result = await checker.check(command.args.split()[0])
        storage.save(result)
        card_bytes = await asyncio.to_thread(render_result_card, result)
        card = BufferedInputFile(card_bytes, filename=f"{result.username}.png")
        caption = result_caption(result)
        if result.detail:
            caption += f"\n\n{result.detail}"
        await message.answer_photo(card, caption=caption)

    @router.message(Command("hunt"))
    async def hunt_command(message: Message, command: CommandObject) -> None:
        if not await require_access(message):
            return
        parts = (command.args or "premium 10").lower().split()
        category = parts[0] if parts else "premium"
        if category not in CATEGORIES:
            await message.answer("Категории: premium, brandable, dictionary, numeric, mixed, pattern.")
            return
        try:
            requested = int(parts[1]) if len(parts) > 1 else 10
        except ValueError:
            await message.answer("Количество должно быть числом. Пример: /hunt brandable 10")
            return
        target = max(1, min(max_hunt_count, requested))
        await message.answer(f"Ищу до {target} свободных username категории {category}…")

        found: list[CheckResult] = []
        attempts = 0
        max_attempts = target * 8
        generated = generator.generate(category)
        candidate_pool = {next(generated) for _ in range(max(300, max_attempts * 6))}
        ranked_candidates = sorted(
            candidate_pool,
            key=lambda value: score_username(value).total,
            reverse=True,
        )[:max_attempts]
        stopped_by_error = False
        for candidate in ranked_candidates:
            if len(found) >= target:
                break
            result = await checker.check(candidate)
            storage.save(result)
            attempts += 1
            if result.availability is Availability.ERROR:
                await message.answer(f"Проверка остановлена: {result.detail or 'ошибка Telegram API'}")
                stopped_by_error = True
                break
            if result.availability is Availability.AVAILABLE:
                found.append(result)

        if not found:
            if not stopped_by_error:
                await message.answer(f"Свободных вариантов не найдено за {attempts} проверок.")
            return
        found.sort(key=lambda item: item.score.total, reverse=True)
        rendered_cards = await asyncio.gather(*(asyncio.to_thread(render_result_card, item) for item in found))
        await message.answer(f"Найдено: {len(found)}. Проверено: {attempts}.")
        for item, card_bytes in zip(found, rendered_cards):
            await message.answer_photo(
                BufferedInputFile(card_bytes, filename=f"{item.username}.png"),
                caption=(
                    f"@{item.username}\nhttps://t.me/{item.username}\n"
                    f"{score_out_of_ten(item.score.total):.1f}/10 / {item.score.category}\n"
                    f"Ориентир: {estimate_market_value(item.username, item.score).display}\n"
                    "Эвристика, не гарантированная цена продажи."
                ),
            )

    @router.message(Command("top"))
    async def top_command(message: Message) -> None:
        if not await require_access(message):
            return
        rows = storage.top_available()
        if not rows:
            await message.answer("История свободных username пока пуста.")
            return
        lines = ["Лучшие свободные username", ""]
        lines.extend(
            f"@{row['username']} / {score_out_of_ten(row['score']):.1f}/10 / {row['category']}"
            for row in rows
        )
        await message.answer("\n".join(lines))

    @router.message(Command("stats"))
    async def stats_command(message: Message) -> None:
        if not await require_access(message):
            return
        summary = storage.summary()
        totals = summary["totals"]
        if not totals["checks"]:
            await message.answer("Статистика пока пуста. Запусти /hunt premium 10.")
            return
        lines = [
            "Username Hunter / статистика",
            "",
            f"Всего проверок: {totals['checks']}",
            f"Свободных найдено: {totals['available']}",
            f"Fragment: {totals['collectible']}",
            f"Средний балл свободных: {score_out_of_ten(totals['average_score'] or 0):.1f}/10",
            "",
            "Категории:",
        ]
        lines.extend(
            f"- {row['category']}: {row['count']} / средний {score_out_of_ten(row['average']):.1f}/10"
            for row in summary["categories"]
        )
        labels = {
            "score": "Общий рейтинг",
            "rarity": "Редкость",
            "brevity": "Краткость",
            "memorability": "Запоминаемость",
            "commercial": "Коммерческий потенциал",
            "visual": "Визуальность",
        }
        lines.extend(("", "Лидеры:"))
        for metric, label in labels.items():
            row = summary["leaders"][metric]
            if row and row["username"]:
                metric_value = score_out_of_ten(row["value"])
                lines.append(f"- {label}: @{row['username']} / {metric_value:.1f}/10")
        await message.answer("\n".join(lines))

    @router.message(Command("history"))
    async def history_command(message: Message, command: CommandObject) -> None:
        if not await require_access(message):
            return
        try:
            page = max(1, int(command.args or "1"))
        except ValueError:
            await message.answer("Формат: /history 2")
            return
        page_size = 20
        total = storage.available_count()
        rows = storage.available_history(page_size, (page - 1) * page_size)
        if not rows:
            await message.answer("На этой странице находок нет.")
            return
        pages = max(1, (total + page_size - 1) // page_size)
        lines = [f"Все находки / страница {page}/{pages}", ""]
        lines.extend(
            f"@{row['username']} / {score_out_of_ten(row['score']):.1f}/10 / {row['category']} / {row['source']}"
            for row in rows
        )
        if page < pages:
            lines.extend(("", f"Следующая: /history {page + 1}"))
        await message.answer("\n".join(lines))

    @router.message(Command("passive"))
    async def passive_command(message: Message) -> None:
        if not await require_access(message):
            return
        state = "включён" if passive_hunt_enabled else "выключен"
        await message.answer(
            "Passive Hunt\n\n"
            f"Статус: {state}\n"
            f"Пакет: {passive_hunt_batch_size}\n"
            f"Интервал: {passive_hunt_interval_seconds // 60} мин.\n"
            f"Лимит: {passive_hunt_daily_limit}/сутки\n"
            f"Минимальный балл: {score_out_of_ten(passive_hunt_min_score):.1f}/10"
        )

    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    return dispatcher


async def run_bot(bot: Bot, dispatcher: Dispatcher) -> None:
    await dispatcher.start_polling(bot)
