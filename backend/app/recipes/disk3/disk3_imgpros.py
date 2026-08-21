"""Disk 3 çeper çıkarımını tek bir fotoğrafta gözle doğrulama aracı.

Ölçüm mantığı burada **tekrarlanmaz**: reçetenin kullandığı `edges.py` çağrılır,
sonuç ekrana çizilir. Böylece pencerede görülen kenarlar, ölçümde kullanılan
kenarların ta kendisidir.

    cd backend
    python -m app.recipes.disk3.disk3_imgpros test_images/disk3/test.png
"""

from __future__ import annotations

import argparse
import sys

import cv2

from app.recipes.disk3 import edges as disk3_edges


def resize_display(image, width: int = 800):
    height, source_width = image.shape[:2]
    scale = width / float(source_width)
    return cv2.resize(image, (width, int(height * scale)), interpolation=cv2.INTER_AREA)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Disk 3 alt-piksel çeper kontrolü")
    parser.add_argument("image", help="Gri tonlamalı okunacak fotoğraf")
    parser.add_argument(
        "--no-window", action="store_true", help="Pencere açmadan sadece sayıları yazdır"
    )
    args = parser.parse_args(argv)

    gray = cv2.imread(args.image, cv2.IMREAD_GRAYSCALE)
    if gray is None:
        print(f"Fotoğraf okunamadı: {args.image}")
        return 1

    try:
        edges = disk3_edges.extract_edges(gray)
    except disk3_edges.EdgeExtractionError as exc:
        print(f"Çeper bulunamadı: {exc}")
        return 1

    print("=== ÖLÇÜM SONUÇLARI (PIKSEL) ===")
    print(f"[YESIL] Dis cember capi   : {edges.outer.diameter_px:.2f} px")
    print(f"        yuvarlaklik       : {edges.outer.roundness:.4f}")
    if edges.chamfer is not None:
        print(f"[PEMBE] Pah genislik      : {edges.chamfer.width_px:.2f} px")
        print(f"[PEMBE] Pah yukseklik     : {edges.chamfer.height_px:.2f} px")
    if edges.pocket is not None:
        print(f"[MAVI]  Cep genislik      : {edges.pocket.width_px:.2f} px")
        print(f"[MAVI]  Cep yukseklik     : {edges.pocket.height_px:.2f} px")
    print("=================================")

    if args.no_window:
        return 0
    cv2.imshow("Disk 3 alt-piksel ceperler", resize_display(disk3_edges.draw_edges(gray, edges)))
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    sys.exit(main())
