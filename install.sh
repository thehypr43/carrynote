#!/bin/sh
# hafiza kurulumu (macOS / Linux). Kullanım:
#   curl -fsSL https://raw.githubusercontent.com/thehypr43/claude-hafiza/main/install.sh | sh
# Komutları ~/.claude/skills altına indirir. Tekrar çalıştırmak günceller.
# Hiçbir projeye dokunmaz; hafıza bir klasörde ancak orada /hafiza-baslat yazınca açılır.
set -eu

base="https://raw.githubusercontent.com/thehypr43/claude-hafiza/main"

if ! command -v python3 >/dev/null 2>&1 && ! command -v python >/dev/null 2>&1; then
    echo "Python bulunamadı. Önce Python 3 kur, sonra bu komutu tekrar çalıştır." >&2
    exit 1
fi

for file in \
    skills/hafiza/scripts/hafiza.py \
    skills/hafiza-baslat/SKILL.md \
    skills/hafiza-manuel/SKILL.md \
    skills/hafiza-oto/SKILL.md \
    skills/hafiza-kapat/SKILL.md \
    skills/hafiza-kontrol/SKILL.md
do
    dest="$HOME/.claude/$file"
    mkdir -p "$(dirname "$dest")"
    curl -fsSL "$base/$file" -o "$dest"
done
# Eski sürümdeki /hafiza komutu artık /hafiza-oto; kalıntısını sil.
rm -f "$HOME/.claude/skills/hafiza/SKILL.md"

echo "hafiza kuruldu."
echo "Kullanmak için: Claude Code'da proje klasöründe bir oturum aç ve /hafiza-baslat yaz."
