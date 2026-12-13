#!/bin/sh
# 《云间城记》城池与平台持久化数据备份脚本（POSIX sh，兼容 Alpine BusyBox / Ubuntu / CentOS）
# 覆盖 data/ 下城池存档 *.json、profiles.json、workshop.json/puzzles.json、pay_orders.json、trade_orders.json 等全部文件。
set -eu

DATA_DIR="${DATA_DIR:-./server/go/city_node/data}"
BACKUP_DIR="${BACKUP_DIR:-./deploy/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

if [ ! -d "$DATA_DIR" ]; then
    echo "backup_data: ERROR data directory not found: $DATA_DIR" >&2
    exit 1
fi

case "$RETENTION_DAYS" in
    ''|*[!0-9]*)
        echo "backup_data: ERROR RETENTION_DAYS must be a non-negative integer, got: $RETENTION_DAYS" >&2
        exit 1
        ;;
esac

mkdir -p "$BACKUP_DIR"

TIMESTAMP="$(date -u +%Y%m%d-%H%M%S)"
ARCHIVE_NAME="yunjian-data-${TIMESTAMP}.tar.gz"
ARCHIVE_PATH="${BACKUP_DIR}/${ARCHIVE_NAME}"
CHECKSUM_PATH="${ARCHIVE_PATH}.sha256"

STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGE_DIR"' EXIT INT TERM

# 先复制一份静态快照再打包，避免服务写盘期间 tar 读到半写文件
cp -a "${DATA_DIR}/." "${STAGE_DIR}/"

FILE_COUNT="$(find "$STAGE_DIR" -type f | wc -l | tr -d ' ')"
if [ "$FILE_COUNT" -eq 0 ]; then
    echo "backup_data: ERROR no files found under $DATA_DIR" >&2
    exit 1
fi

tar -czf "$ARCHIVE_PATH" -C "$STAGE_DIR" .

# 校验压缩包可读性与完整性
tar -tzf "$ARCHIVE_PATH" >/dev/null

# 生成并校验 SHA-256
(
    cd "$BACKUP_DIR"
    sha256sum "$ARCHIVE_NAME" > "${ARCHIVE_NAME}.sha256"
    sha256sum -c "${ARCHIVE_NAME}.sha256" >/dev/null
)

# 清理超过保留天数的旧归档与校验文件
PRUNED_COUNT="$(find "$BACKUP_DIR" -maxdepth 1 -type f \( -name 'yunjian-data-*.tar.gz' -o -name 'yunjian-data-*.tar.gz.sha256' \) -mtime +"$RETENTION_DAYS" | wc -l | tr -d ' ')"
if [ "$PRUNED_COUNT" -gt 0 ]; then
    find "$BACKUP_DIR" -maxdepth 1 -type f \( -name 'yunjian-data-*.tar.gz' -o -name 'yunjian-data-*.tar.gz.sha256' \) -mtime +"$RETENTION_DAYS" -exec rm -f {} +
fi

echo "backup_data: OK archive=${ARCHIVE_PATH} files=${FILE_COUNT} checksum=${CHECKSUM_PATH} pruned=${PRUNED_COUNT}"
