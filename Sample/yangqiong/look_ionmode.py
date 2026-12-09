sample_mgf = "/data2/jiangsiyu/project/Sample/all_sample_score_0_1_0.7.mgf"

missing_ionmode_count = 0
total_count = 0

current_title = ""
current_matched_id = ""

with open(sample_mgf, "r", encoding="utf-8", errors="ignore") as f:

    has_ionmode = False

    for line in f:

        line = line.strip()

        # =========================
        # 新谱图开始
        # =========================
        if line == "BEGIN IONS":

            has_ionmode = False
            current_title = ""
            current_matched_id = ""

            total_count += 1

        # =========================
        # TITLE
        # =========================
        elif line.startswith("TITLE="):

            current_title = line.replace("TITLE=", "")

        # =========================
        # matched_spectrum_id
        # =========================
        elif line.startswith("matched_spectrum_id="):

            current_matched_id = line.replace(
                "matched_spectrum_id=", ""
            )

        # =========================
        # ionmode
        # =========================
        elif line.lower().startswith("ionmode="):

            value = line.split("=", 1)[1].strip()

            if value != "":
                has_ionmode = True

        # =========================
        # 谱图结束
        # =========================
        elif line == "END IONS":

            if not has_ionmode:

                missing_ionmode_count += 1

                print("\n缺失IONMODE:")
                print(f"matched_spectrum_id = {current_matched_id}")
                print(f"TITLE = {current_title}")

print("\n=========================")
print(f"总谱图数: {total_count}")
print(f"缺失IONMODE谱图数: {missing_ionmode_count}")