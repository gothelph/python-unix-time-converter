import argparse
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import re


EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
MICROSECONDS = {"s": 1_000_000, "ms": 1000}


def utc_offset(text: str) -> timezone:
    if text == "Z":
        return timezone.utc
    match = re.fullmatch(r"([+-])([0-9]{2}):([0-9]{2})", text)
    if match:
        sign, hours, minutes = match.groups()
        if int(hours) < 24 and int(minutes) < 60:
            delta = timedelta(hours=int(hours), minutes=int(minutes))
            return timezone(delta if sign == "+" else -delta)
    raise argparse.ArgumentTypeError("смещение должно быть Z или ±ЧЧ:ММ")


def as_datetime(text: str) -> datetime:
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                    r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", text) is None:
        raise ValueError("нужна дата с временем и смещением, например 2026-01-01T00:00:00+03:00")
    return datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)


def epoch_number(value: str, unit: str) -> int:
    if re.fullmatch(r"[+-]?[0-9]{1,17}(?:\.[0-9]{1,6})?", value) is None:
        raise ValueError("ожидается десятичное число с точкой, до шести знаков после точки")
    microseconds = Decimal(value) * MICROSECONDS[unit]
    if microseconds != microseconds.to_integral_value():
        raise ValueError("нужна точность до одной микросекунды")
    return int(microseconds)


def timestamp(moment: datetime, unit: str) -> str:
    difference = moment - EPOCH
    microseconds = (difference.days * 86_400 + difference.seconds) * 1_000_000 + difference.microseconds
    value = f"{Decimal(microseconds) / MICROSECONDS[unit]:f}"
    return value.rstrip("0").rstrip(".") if "." in value else value


def main() -> int:
    parser = argparse.ArgumentParser(description="Конвертер Unix-времени.")
    commands = parser.add_subparsers(dest="command", required=True)
    decode = commands.add_parser("from-epoch", help="из числа в дату и время")
    decode.add_argument("value")
    decode.add_argument("--unit", choices=tuple(MICROSECONDS), default="s")
    decode.add_argument("--offset", type=utc_offset, default=timezone.utc)
    encode = commands.add_parser("to-epoch", help="из даты и времени в число")
    encode.add_argument("value")
    encode.add_argument("--unit", choices=tuple(MICROSECONDS), default="s")
    args = parser.parse_args()

    try:
        if args.command == "from-epoch":
            moment = EPOCH + timedelta(microseconds=epoch_number(args.value, args.unit))
            print(moment.astimezone(args.offset).isoformat())
        else:
            print(timestamp(as_datetime(args.value), args.unit))
    except (ValueError, OverflowError) as error:
        parser.exit(1, f"Ошибка преобразования — {error}.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
