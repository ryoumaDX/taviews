#!/usr/bin/env python3
"""
英語メール返信アシスタント
- 受け取った英語メールを貼り付け
- 返信の種類を選択
- 承認後に自動送信
"""

import smtplib
import json
import os
import getpass
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "email_config.json")

RESPONSE_OPTIONS = [
    {
        "id": 1,
        "label": "① 見積ありがとうございました。添付しますので確認ください。",
        "body": (
            "Thank you for your email.\n\n"
            "Please find our quotation attached for your review. "
            "Should you have any questions, please do not hesitate to contact us.\n\n"
            "Best regards,\n{name}"
        ),
    },
    {
        "id": 2,
        "label": "② 見積ありがとうございました。作成次第お送りします。",
        "body": (
            "Thank you for your inquiry.\n\n"
            "We are currently preparing the quotation and will send it to you as soon as it is ready. "
            "We appreciate your patience.\n\n"
            "Best regards,\n{name}"
        ),
    },
    {
        "id": 3,
        "label": "③ 了解しました。内容を確認します。",
        "body": (
            "Thank you for your email.\n\n"
            "I have received your message and will review the contents shortly. "
            "I will get back to you as soon as possible.\n\n"
            "Best regards,\n{name}"
        ),
    },
    {
        "id": 4,
        "label": "④ 少しお時間をいただけますか？（回答に時間がかかる場合）",
        "body": (
            "Thank you for your email.\n\n"
            "I apologize for the inconvenience, but could you please give us a little more time to respond? "
            "We will get back to you as soon as possible.\n\n"
            "Best regards,\n{name}"
        ),
    },
    {
        "id": 5,
        "label": "⑤ ありがとうございます。承りました。（シンプルな受領確認）",
        "body": (
            "Thank you for your email.\n\n"
            "We have received your message and will respond accordingly.\n\n"
            "Best regards,\n{name}"
        ),
    },
    {
        "id": 6,
        "label": "⑥ その他（自由に本文を入力）",
        "body": None,
    },
]


def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def setup_config():
    print("\n=== 初回設定 ===")
    print("Gmailの場合、パスワードは「アプリパスワード」を使ってください。")
    print("（Googleアカウント → セキュリティ → アプリパスワード）\n")
    config = {}
    config["smtp_server"] = input("SMTPサーバー [smtp.gmail.com]: ").strip() or "smtp.gmail.com"
    port_input = input("SMTPポート [587]: ").strip()
    config["smtp_port"] = int(port_input) if port_input else 587
    config["email"] = input("あなたのメールアドレス: ").strip()
    config["password"] = getpass.getpass("パスワード（アプリパスワード）: ")
    config["name"] = input("署名に使う名前（例: 山田 太郎）: ").strip()
    save_config(config)
    print("設定を保存しました。\n")
    return config


def multiline_input(prompt):
    """空行を2回連続で入力したら終了"""
    print(prompt)
    lines = []
    empty_streak = 0
    while True:
        line = input()
        if line == "":
            empty_streak += 1
            if empty_streak >= 2:
                break
            lines.append(line)
        else:
            empty_streak = 0
            lines.append(line)
    # 末尾の空行を取り除く
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def parse_email(raw):
    """From / Subject / 返信先メールアドレス を簡易的に抽出"""
    sender_name = "Sir/Madam"
    sender_email = ""
    subject = ""

    for line in raw.split("\n"):
        stripped = line.strip()
        lower = stripped.lower()
        if lower.startswith("from:"):
            value = stripped[5:].strip()
            if "<" in value and ">" in value:
                sender_name = value.split("<")[0].strip().strip('"').strip("'")
                sender_email = value.split("<")[1].rstrip(">").strip()
            elif "@" in value:
                sender_email = value
            if not sender_name or "@" in sender_name:
                sender_name = "Sir/Madam"
        elif lower.startswith("subject:"):
            subject = stripped[8:].strip()

    return sender_name, sender_email, subject


def build_greeting(sender_name):
    if sender_name and sender_name != "Sir/Madam":
        first = sender_name.split()[0]
        return f"Dear {first},"
    return "Dear Sir/Madam,"


def send_email(config, to_addr, subject, body):
    msg = MIMEMultipart()
    msg["From"] = f"{config.get('name', '')} <{config['email']}>"
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    with smtplib.SMTP(config["smtp_server"], config["smtp_port"]) as server:
        server.ehlo()
        server.starttls()
        server.login(config["email"], config["password"])
        server.sendmail(config["email"], to_addr, msg.as_string())


def main():
    print("=" * 55)
    print("  英語メール返信アシスタント")
    print("=" * 55)

    config = load_config()
    if not config.get("email"):
        config = setup_config()

    while True:
        print("\n" + "=" * 55)
        raw = multiline_input(
            "受信メールを貼り付けてください（空行×2で確定 / quit で終了）:"
        )

        if raw.strip().lower() == "quit" or raw.strip() == "":
            if raw.strip().lower() == "quit":
                print("終了します。")
                break
            continue

        sender_name, sender_email, subject = parse_email(raw)

        print(f"\n  送信者 : {sender_name}")
        print(f"  アドレス: {sender_email or '（未検出）'}")
        print(f"  件名   : {subject or '（未検出）'}")

        print("\n" + "-" * 55)
        print("返信の種類を選んでください：\n")
        for opt in RESPONSE_OPTIONS:
            print(f"  {opt['label']}")
        print("-" * 55)

        while True:
            choice_str = input(f"番号 (1〜{len(RESPONSE_OPTIONS)}): ").strip()
            if choice_str.isdigit() and 1 <= int(choice_str) <= len(RESPONSE_OPTIONS):
                break
            print("  ※ 正しい番号を入力してください。")

        selected = RESPONSE_OPTIONS[int(choice_str) - 1]

        if selected["body"] is None:
            custom_body = multiline_input("\n本文を英語で入力してください（空行×2で確定）:")
            body_content = custom_body
        else:
            body_content = selected["body"].format(name=config.get("name", ""))

        greeting = build_greeting(sender_name)
        full_body = f"{greeting}\n\n{body_content}"
        reply_subject = f"Re: {subject}" if subject else "Re: Your email"

        to_addr = sender_email
        if not to_addr:
            to_addr = input("\n送信先メールアドレスを入力してください: ").strip()

        print("\n" + "=" * 55)
        print("【作成された返信メール】")
        print("-" * 55)
        print(f"To     : {to_addr}")
        print(f"Subject: {reply_subject}")
        print("-" * 55)
        print(full_body)
        print("=" * 55)

        while True:
            action = input("\n[y] 送信  [e] 編集  [n] キャンセル : ").strip().lower()
            if action in ("y", "e", "n"):
                break

        if action == "e":
            print("\n件名を変更する場合は入力（そのままEnterでスキップ）:")
            new_subject = input().strip()
            if new_subject:
                reply_subject = new_subject

            full_body = multiline_input("本文を入力してください（空行×2で確定）:")
            action = "y"

        if action == "y":
            try:
                print("\n送信中...")
                send_email(config, to_addr, reply_subject, full_body)
                print("送信完了しました！")
            except Exception as e:
                print(f"送信エラー: {e}")
                print("設定を確認してください（email_config.json または再設定）。")
                reset = input("設定をやり直しますか？ [y/n]: ").strip().lower()
                if reset == "y":
                    config = setup_config()
        else:
            print("送信をキャンセルしました。")

        cont = input("\n別のメールを処理しますか？ [y/n]: ").strip().lower()
        if cont != "y":
            print("終了します。")
            break


if __name__ == "__main__":
    main()
