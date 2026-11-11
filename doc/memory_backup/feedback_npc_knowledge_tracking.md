---
name: feedback_npc_knowledge_tracking
description: "每個 NPC 對每件事的知情度與參與度不同,寫對白/行動前要校驗他到底知不知道、在不在場,別預設全知"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: bbda6d9b-a5b5-42c3-abd3-884ee8e49921
---

玩家指出的老問題:NPC 對每件事的知情程度、參與程度不一,我常預設上帝視角、讓不該知道的人講得像他早知道。

**Why:** 破壞沉浸感與邏輯一致性;有人沒在場、沒人告訴過他,卻能引用該事=穿幫。

**How to apply:** 靠兩件東西治——gm_arcs「知情/參與矩陣」(誰知道什麼、到什麼程度、在不在場) + setting/save「知情校驗工序」。每個 NPC 開口或因某事行動前逐項過:①查矩陣他知不知道(沒查到=預設不知)②知多少(全/半/只風聲/被誤導版),只能講他那一格,別越界也別漏餡③不在場的話消息怎麼來的(親歷/被告知/八卦/信/報紙/偷聽),沒有合理管道=不知道④知道≠會說出口(敢不敢講、想不想講另計)。每次有新洩密/揭露,gm_notes 狀態更新順手補一行「知情變動:X 現在知道 Y 到什麼程度」讓矩陣保持最新。相關 [[feedback_genuine_self_audit]]、[[project_hogwarts_gm_engine]]。
