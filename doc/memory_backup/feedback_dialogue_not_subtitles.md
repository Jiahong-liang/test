---
name: feedback_dialogue_not_subtitles
description: 霍格華茲第三局對白別寫成字幕——省字到不通、單字回答、GM歸納詞、每句都是漂亮反擊；要像台灣十三歲小孩真的在講話
metadata:
  node_type: memory
  type: feedback
  originSessionId: 782416d2-ef19-4726-a733-c4e38441145b
  modified: 2026-11-03T06:24:50.290Z
---

對白別寫成「字幕／機智問答」。四種病形：①省主詞受詞到不通（「妳在寫 Marlowe」→「妳在寫跟 Marlowe 有關的事吧」）②回答太乾脆只回一兩字（「要。」→「不知道耶，應該會吧」）③用 GM 歸納詞（「妳很有用」→「妳昨天幫我很多忙」）④每句設計成接得漂亮的反擊（「寫蝸牛不用劃」「你的臉有問」「我沒有急」）。

**Why:** 玩家 2026/11/3 #303 指出，說前面一直有、越來越嚴重。病因＝`00_rules` 三之二「刪一半」被我用來刪句內的字＋`02_registry` 句法卡「極短／訊息密度高」把「話少」讀成「省字」。

**How to apply:** 刪只刪整句；留下的句子主詞受詞語氣詞齊全；回答可以不確定、可以多講半句理由；一場最多一句漂亮的話。寫前看 `00_rules` 範文五（改寫對照），寫完跑 `tic_scan.py` 的〔短句連發〕。相關：[[feedback_exemplars_not_quotas]]、[[feedback_natural_dialogue]]、[[feedback_no_rebuttal_triplet]]。
