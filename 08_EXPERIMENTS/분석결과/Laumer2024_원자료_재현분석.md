# 공개 실험 원자료 직접 분석: Laumer et al. (2024) 4대 유인원 장난 놀림 데이터셋

- **원자료 파일**: `08_EXPERIMENTS/원본데이터/rspb20232345_si_003.xlsx` (Figshare `10.6084/m9.figshare.c.7043065`, Article `25062424`, 56,549 bytes)
- **표본 구조**: 총 **142개** 개별 행(사건) × **67개** 컬럼 (개별 행동 사건 식별 가능!)
- **종별 분포 (`Species`)**: {'o': 31, 'b': 20, 'c': 84, 'g': 7}
- **결측값(`` / `NA`) 보유 컬럼 수**: {len(missing_counts)} / {len(headers)}

## 전체 컬럼 목록 (일부)
`Event number`, `Clip title`, `Species`, `Actor_name`, `Actor_age`, `Recipient_name`, `Recipient_age`, `Start`, `End`, `Duration`, `Behavioral_context_teaser`, `Teaser_relaxed`, `Behavioral_context_target`, `Target_relaxed`, `Sum_teasing_criteria`, `Sum_play_criteria`, `one_sided`, `One_sided_entire`, `surprise`, `look_reaction`, `Dominance_display`, `Waving_body`, `Other`, `Escal_elab`, `Repetition`, `mutual_enjoyment`, `Actor_play_signal`, `Recipient_play_signal`, `Role reversal`, `Rough_and_tumble_play` ... (총 67개)

## 주요 변수 분포 (원자료 Python 재계산 결과)
- **Species**: {'o': 31, 'b': 20, 'c': 84, 'g': 7}
- **Actor_age**: {'juvenile': 102, 'adult': 40}
- **Recipient_age**: {'adult': 96, 'juvenile': 46}
- **Teaser_relaxed**: {'notrelaxed': 45, 'relaxed': 87, 'NA': 10}
- **Target_relaxed**: {'NA': 9, 'notrelaxed': 29, 'relaxed': 104}
- **Sum_teasing_criteria**: {'4': 58, '3': 68, '5': 3, '2': 13}
- **Sum_play_criteria**: {'0': 17, '2': 40, '1': 39, '3': 27, '5': 3, '4': 16}
- **one_sided**: {'1': 132, '0': 10}
- **One_sided_entire**: {'1': 95, '0': 47}
- **surprise**: {'0': 110, '1': 31, 'na': 1}
- **look_reaction**: {'1': 124, '0': 14, 'na': 4}
- **Dominance_display**: {'0': 133, '1': 9}
- **Waving_body**: {'1': 31, '0': 111}
- **Other**: {'0': 119, '1': 23}
- **Escal_elab**: {'1': 88, '0': 54}
- **Repetition**: {'1': 120, '0': 22}
- **mutual_enjoyment**: {'0': 84, '1': 57, 'na': 1}
- **Actor_play_signal**: {'0': 87, '1': 53, 'na': 2}
- **Recipient_play_signal**: {'0': 109, '1': 32, 'na': 1}
- **Role reversal**: {'0': 108, '1': 34}
- **Rough_and_tumble_play**: {'0': 84, '1': 58}
- **spontaneous_initiation**: {'0': 99, '1': 43}
- **Relaxed_context_for_both**: {'na': 9, '0': 73, '1': 60}
- **Target_play**: {'0': 103, '2': 15, '1': 17, '3': 6, '4': 1}
- **Target_affiliative**: {'0': 106, '1': 20, '3': 3, '2': 13}
- **Target_1stPlayAffiliation**: {'0': 105, '1': 37}
- **Target_ignores**: {'2': 15, '1': 58, '0': 66, '3': 3}
- **Target_moves_away**: {'0': 95, '1': 7, '2': 21, '4': 7, '3': 9, '3, 5': 1, '2, 4': 1}
- **Target_mild_aversive**: {'1': 32, '2': 29, '0': 74, '2, 4': 1, '3': 4, '1, 3': 2}
- **Target_aggression**: {'0': 129, '3': 2, '1': 6, '2': 5}
- **Hindering_activity**: {'0': 133, '1': 9}
- **Hindering_movement**: {'0': 122, '1': 20}
- **Hiding**: {'0': 141, '1': 1}
- **Pulling_body**: {'0': 135, '1': 7}
- **Tickling**: {'0': 135, '1': 7}
- **Poking**: {'1': 49, '0': 93}
- **Hitting**: {'0': 114, '1': 28}
- **Body_slam**: {'0': 126, '1': 16}
- **Poking_object**: {'0': 140, '1': 2}
- **Hitting_object**: {'0': 138, '1': 4}
- **Offer_withdrawal**: {'0': 140, '1': 2}
- **Offer_withdrawal_object**: {'0': 140, '1': 2}
- **Pulling_hair**: {'0': 136, '1': 6}
- **Stealing**: {'0': 134, '1': 8}
- **Swinging**: {'0': 128, '1': 14}
- **Swinging_object**: {'0': 136, '1': 6}
- **Tug_of_war**: {'0': 138, '1': 4}
- **Violating_personal_space**: {'0': 134, '1': 8}
- **Approach**: {'1': 89, '2': 10, '0': 37, '3': 3, 'na': 3}
- **Category_target_teaser_stopping**: {'1': 38, '2': 57, '3': 30, 'na': 5, '1, 2': 12}
- **1st play signal shown by the actor: sumersault**: {'1': 12, '0': 41}
- **1st play signal shown by the actor: hand raise**: {'0': 45, '1': 8}
- **1st play signal shown by the actor: play face**: {'0': 22, '1': 31}
- **1st play signal shown by the actor: head-butt**: {'0': 52, '1': 1}
- **Play signal shown when initiating teasing=1, during/afterwards=0**: {'1': 14, '0': 35, 'na': 4}
- **Movement final hold of the first play signal (yes=1, no=0)**: {'0': 50, '1': 1, 'na': 2}