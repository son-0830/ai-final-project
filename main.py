# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import sys
import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    try:
        with open(경로, encoding="utf-8") as f:
            for 행 in csv.DictReader(f):
                행들.append(행)
    except FileNotFoundError:
        sys.exit("파일을 찾을 수 없습니다: %s" % 경로)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}
    # 음수를 허용하는 도메인(소비기록 = 환불)은 -최댓값까지 받는다
    if 설정.get("음수허용", False):
        최솟값 = -설정["최댓값"]
    else:
        최솟값 = 0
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

        if 값 < 최솟값 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 분류별_집계(남김):
    """분류마다 합계 · 건수 · 최댓값을 한 번에 센다."""
    합계, 건수, 최대 = {}, {}, {}
    for 날짜, 분류, 값 in 남김:
        합계[분류] = 합계.get(분류, 0) + 값
        건수[분류] = 건수.get(분류, 0) + 1
        if 분류 not in 최대 or 값 > 최대[분류]:
            최대[분류] = 값
    return 합계, 건수, 최대


def 표_출력(제목, 표, 단위):
    """분류별 숫자 표를 큰 값부터 찍는다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    합계, 건수, 최대 = 분류별_집계(남김)

    표_출력("분류별 합계", 합계, 단위)
    표_출력("분류별 건수", 건수, "건")
    표_출력("분류별 최댓값", 최대, 단위)

    print()
    if len(남김) > 0:
        전체합 = sum(값 for 날짜, 분류, 값 in 남김)
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 찾기(남김, 검색어):
    """분류 이름에 검색어가 들어간 행만 골라 돌려준다."""
    return [(날짜, 분류, 값) for 날짜, 분류, 값 in 남김 if 검색어 in 분류]


def 찾기_출력(남김, 검색어, 설정):
    """검색어로 찾은 분류만 건수 · 합계 · 최댓값 · 평균으로 요약해 찍는다."""
    단위 = 설정["단위"]
    찾은 = 찾기(남김, 검색어)

    print()
    print("[찾기: %s]" % 검색어)
    if not 찾은:
        모든_분류 = sorted(set(분류 for 날짜, 분류, 값 in 남김))
        print("  '%s' 가 들어간 분류가 없습니다. (있는 분류: %s)"
              % (검색어, " · ".join(모든_분류)))
        return

    합계, 건수, 최대 = 분류별_집계(찾은)
    for 분류 in sorted(합계, key=lambda k: -합계[k]):
        print("  %s" % 분류)
        print("    건수   %10s 건" % format(건수[분류], ","))
        if 설정.get("음수허용", False):
            음수 = [값 for 날짜, 분, 값 in 찾은 if 분 == 분류 and 값 < 0]
            print("    %s   %10s 건  (%s %s)" % (
                설정["음수뜻"], len(음수), format(sum(음수), ","), 단위))
        print("    합계   %10s %s" % (format(합계[분류], ","), 단위))
        print("    최댓값 %10s %s" % (format(최대[분류], ","), 단위))
        print("    평균   %10s %s" % (format(합계[분류] / 건수[분류], ",.1f"), 단위))


def 화면_띄우기(남김, 버림, 설정):
    """요약을 작은 창(Tkinter)에 띄운다. 찾기 칸에 분류를 넣으면 그 분류만 보인다."""
    import tkinter as tk
    from tkinter import ttk

    단위 = 설정["단위"]
    창 = tk.Tk()
    창.title("%s 분석" % 설정["이름"])

    # 맨 위: 행 수 요약
    요약 = "분석 %d행 · 버림 %d행" % (len(남김), sum(버림.values()))
    if 설정.get("음수허용", False):
        음수 = [값 for 날짜, 분류, 값 in 남김 if 값 < 0]
        요약 += " · %s %d건 (%s %s)" % (
            설정["음수뜻"], len(음수), format(sum(음수), ","), 단위)
    tk.Label(창, text=요약).pack(padx=10, pady=(10, 5))

    # 가운데: 찾기 칸과 버튼
    찾기줄 = tk.Frame(창)
    찾기줄.pack(padx=10, pady=5, fill="x")
    tk.Label(찾기줄, text="분류 찾기").pack(side="left")
    검색칸 = tk.Entry(찾기줄)
    검색칸.pack(side="left", fill="x", expand=True, padx=5)

    # 아래: 분류별 표와 평균
    열들 = ("분류", "건수", "합계", "최댓값")
    표 = ttk.Treeview(창, columns=열들, show="headings", height=8)
    for 열 in 열들:
        표.heading(열, text=열)
        표.column(열, anchor="e", width=120)
    표.column("분류", anchor="w", width=90)
    표.pack(padx=10, pady=5)
    평균글 = tk.Label(창, text="")
    평균글.pack(padx=10, pady=(0, 10))

    def 표_채우기(행들):
        """행 목록으로 표와 평균을 새로 그린다."""
        for 칸 in 표.get_children():
            표.delete(칸)
        합계, 건수, 최대 = 분류별_집계(행들)
        for 분류 in sorted(합계, key=lambda k: -합계[k]):
            표.insert("", "end", values=(
                분류,
                "%s 건" % format(건수[분류], ","),
                "%s %s" % (format(합계[분류], ","), 단위),
                "%s %s" % (format(최대[분류], ","), 단위)))
        if 행들:
            평균 = sum(값 for 날짜, 분류, 값 in 행들) / len(행들)
            평균글.config(text="평균: %s %s" % (format(평균, ",.1f"), 단위))
        else:
            평균글.config(text="'%s' 가 들어간 분류가 없습니다" % 검색칸.get().strip())

    def 찾기_누름(event=None):
        표_채우기(찾기(남김, 검색칸.get().strip()))

    def 전체_누름():
        검색칸.delete(0, "end")
        표_채우기(남김)

    tk.Button(찾기줄, text="찾기", command=찾기_누름).pack(side="left")
    tk.Button(찾기줄, text="전체", command=전체_누름).pack(side="left", padx=(5, 0))
    검색칸.bind("<Return>", 찾기_누름)       # 엔터를 눌러도 찾는다

    표_채우기(남김)
    창.mainloop()


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))
    if 설정.get("음수허용", False):
        음수_행 = [값 for 날짜, 분류, 값 in 남김 if 값 < 0]
        print("%s 행 수: %d  (합계에서 뺍니다, 총 %s %s)" % (
            설정["음수뜻"], len(음수_행), format(sum(음수_행), ","), 설정["단위"])) 

    # py main.py --화면  : 작은 창에 요약을 띄운다
    # py main.py 쇼핑    : 그 분류만 요약한다
    if len(sys.argv) > 1 and sys.argv[1] == "--화면":
        화면_띄우기(남김, 버림, 설정)
    elif len(sys.argv) > 1:
        찾기_출력(남김, sys.argv[1], 설정)
    else:
        분석하고_출력하기(남김, 설정)


if __name__ == "__main__":
    main()
