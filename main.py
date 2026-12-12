# -*- coding: utf-8 -*-
"""배달 주문 CSV를 정제하고 음식종류별 합계, 건수, 최댓값을 분석한다.

실행 예시
    python main.py 배달주문
    python main.py 배달주문 --find 피자
    python main.py 배달주문 --save
"""
import argparse
import csv

import config

def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    이미_본_주문 = set()
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0, "중복": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        주문 = (행[설정["날짜열"]], 분류, 값)

        if 주문 in 이미_본_주문:
            버림["중복"] += 1
            continue

        이미_본_주문.add(주문)
        남김.append(주문)

    return 남김, 버림


def 분류별_집계(남김):
    """분류별 합계, 건수, 최댓값을 한 번에 계산한다."""
    집계 = {}
    for _, 분류, 값 in 남김:
        if 분류 not in 집계:
            집계[분류] = {"합계": 0, "건수": 0, "최댓값": 값}

        통계 = 집계[분류]
        통계["합계"] += 값
        통계["건수"] += 1
        통계["최댓값"] = max(통계["최댓값"], 값)

    return 집계


def 분석하고_출력하기(남김, 설정):
    """분류별 집계와 전체 평균을 화면에 출력한다."""
    단위 = 설정["단위"]
    집계 = 분류별_집계(남김)

    for 항목, 표시단위 in [("합계", 단위), ("건수", "건"), ("최댓값", 단위)]:
        print()
        print(f"[분류별 {항목}]")
        정렬순서 = sorted(집계, key=lambda 분류: 집계[분류][항목], reverse=True)
        for 분류 in 정렬순서:
            값 = 집계[분류][항목]
            print(f"  {분류:<12} {값:>10,} {표시단위}")

    print()
    if 남김:
        전체합 = sum(통계["합계"] for 통계 in 집계.values())
        print(f"전체 평균: {전체합 / len(남김):.1f} {단위}")
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 검색_결과_출력(집계, 검색어, 단위):
    """입력한 음식종류의 합계, 건수, 최댓값을 출력한다."""
    분류 = 검색어.strip()
    if 분류 not in 집계:
        print(f"검색 결과가 없습니다: {분류}")
        return

    통계 = 집계[분류]
    print(f"[{분류} 검색 결과]")
    print(f"합계: {통계['합계']:,} {단위}")
    print(f"건수: {통계['건수']} 건")
    print(f"최댓값: {통계['최댓값']:,} {단위}")


def 집계_CSV_저장(집계, 설정):
    """음식종류별 집계를 합계가 큰 순서로 CSV에 저장한다."""
    파일명 = f"{설정['이름']}_집계.csv"
    with open(파일명, "w", encoding="utf-8-sig", newline="") as 파일:
        작성기 = csv.writer(파일)
        작성기.writerow([설정["분류열"], "합계", "건수", "최댓값"])

        for 분류 in sorted(집계, key=lambda 이름: 집계[이름]["합계"], reverse=True):
            통계 = 집계[분류]
            작성기.writerow([분류, 통계["합계"], 통계["건수"], 통계["최댓값"]])

    return 파일명


def main():
    파서 = argparse.ArgumentParser(description="배달 주문 통계를 확인합니다.")
    파서.add_argument("도메인", nargs="?", default=config.사용할_도메인, choices=config.DOMAINS)
    파서.add_argument(
        "도메인",
        nargs="?",
        default=config.사용할_도메인,
        choices=config.DOMAINS,
        help="분석할 데이터 이름",
    )
    파서.add_argument("--find", metavar="음식종류", help="입력한 음식종류 검색")
    파서.add_argument("--save", action="store_true", help="전체 집계를 CSV로 저장")
    옵션 = 파서.parse_args()

    설정 = config.DOMAINS[옵션.도메인]
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    if 옵션.find is None and not 옵션.save:
        분석하고_출력하기(남김, 설정)
        return

    집계 = 분류별_집계(남김)

    if 옵션.find is not None:
        검색_결과_출력(집계, 옵션.find, 설정["단위"])

    if 옵션.save:
        파일명 = 집계_CSV_저장(집계, 설정)
        print(f"저장 완료: {파일명}")


if __name__ == "__main__":
    main()