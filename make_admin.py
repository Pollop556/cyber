# make_admin.py
# Запускать из папки cyberarena/: python make_admin.py
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

import database as db
import db.users as users_db


def main():
    print("=" * 50)
    print("  CyberArena — Назначение администратора")
    print("=" * 50)

    db.init_db()

    steam_id = input("\nВведите Steam ID пользователя: ").strip()
    if not steam_id:
        print("[!] Steam ID не может быть пустым.")
        sys.exit(1)

    user = users_db.get_user_by_steam_id(steam_id)
    if not user:
        print(f"\n[!] Пользователь со Steam ID '{steam_id}' не найден.")
        print("    Пользователь должен хотя бы раз войти через Steam на сайте.")
        sys.exit(1)

    print(f"\nНайден пользователь:")
    print(f"  ID:       {user['id']}")
    print(f"  Имя:      {user['username']}")
    print(f"  Steam ID: {user['steam_id']}")
    print(f"  Страна:   {user.get('country') or '—'}")
    print(f"  Админ:    {'Да' if user.get('is_admin') else 'Нет'}")

    if user.get("is_admin"):
        print("\n[i] Этот пользователь уже является администратором.")
        sys.exit(0)

    confirm = input("\nНазначить администратором? [y/N]: ").strip().lower()
    if confirm != "y":
        print("[i] Операция отменена.")
        sys.exit(0)

    result = users_db.grant_admin(steam_id)
    if result:
        print(f"\n[OK] Пользователь '{result['username']}' теперь администратор!")
    else:
        print("\n[!] Не удалось назначить администратора.")
        sys.exit(1)

    print("=" * 50)


if __name__ == "__main__":
    main()
