# PQIMS Engage • A-QRM 1.1.0
**Training build. Use synthetic data only.** All approval labels refer to training attestations. This build cannot authorize release or a regulated quality decision.

## Connect a host
Read Integration-Guide.html. After extracting to a permanent location, run Configure.cmd on Windows or sh Configure.sh on Linux/macOS. Merge the selected snippet in connectors/generated into your host settings. Start the workstation and keep it running. Use the demo tool to confirm F3 and RPN 60. Risk simulator runs the same preview as the external tool. Integration inbox lets reviewer or owner check submitted data and sign to create a draft. Future status and scores are private unless the reviewer enables sharing with the receipt holder. No external tool can approve or close a record.

## First launch
1. Extract the ZIP. Use Python 3.10 or newer with SQLite. No pip install. Windows users can double-click Start.cmd. On Linux or macOS run `sh Start.sh` in a terminal. Alternatively run `python Engage.pyz`.
2. Open http://127.0.0.1:8765/ on that computer. Use that IP address exactly. Keep the terminal open. Stop with Ctrl+C. If port 8765 is occupied, set QRM_PORT to a free local port before starting both server and client.
3. The first run generates seven random training credentials in **Training-accounts.txt** in the **PQIMS-Engage-1.1** folder under your personal home folder. Windows users can paste `%USERPROFILE%\PQIMS-Engage-1.1` into Explorer. The console prints the path. Secure this file and move it to a protected location after distribution. No universal password. No recovery service.
4. Start with **reviewer**. The other IDs are **reviewer2**, **owner**, **manager**, **head**, **challenge** and **qp**. Sign out to change account. Re-enter the same ID and password for every attestation. A session times out after 20 minutes of inactivity. Six unsuccessful attempts trigger a five-minute cooldown.
5. Keep the old pilot folder separate. Previous v0.1 and RC1 databases must stay separate. No history migration is supplied. For a fresh sandbox set QRM_HOME to a different empty private folder. Back up the complete data directory with the process stopped. Never leave the database without its matching seal.key and exact application version. The database is local and unencrypted.

## Guided example • 60 → 10 → F4
- Select New case, then Fill synthetic example. Review and sign. Open Confirm triage and fill the example again. Repeat for Select tool, Assess failure mode and Verify controls. The button replaces the current form fields. Confirm FMECA. Expect F3, 60 HIGH, CAPA_MANDATORY, then 10 LOW with critical flag, QA_MANAGER and 90 days. Rejected attempts appear under Audit on refresh.
- Open Submit for review and type a conclusion. Sign. Sign out, sign in as manager, review the exported history and evidence, choose Accept residual risk, enter the signature meaning and sign. This is a training state only.
- Return as reviewer and choose Write knowledge. Complete all five fields with synthetic evidence and gap status. Open Report signal and enter "Two additional instruments identified". Expect revision 2, U4, F4 and REOPENED. Previous decisions remain in the audit export.
- Re-triage with the same evidence. FMECA_LIMITED requires head authorization of an action, owner and due date. For FMECA+FTA add a fourth source e.g. Q-01 | quantitative | synthetic independent A and B probabilities, 100000 and 200000 per million. Select the method and enter the two probabilities, gate and independence rationale. The supplemental OR result is 0.28. RPN remains independent. After controls and submission use challenge for the report, head for any gap authorization and final review, and qp when configured. If the challenger was listed on the team, start a new revision with an independent participant.
- Press Verify & replay. Export record downloads the history including sensitive excerpts and advisory output. The on-screen state only shows the last revision. Full history is in the export.
- For periodic review, refresh knowledge before the displayed evidence expiry, especially for annual reviews. If the clock reaches expiry first, the application reopens the case. Do not alter the workstation clock. The offline tests demonstrate time-dependent behavior using supplied dates.

## Evidence and AI
Assistant → Find evidence runs without a model. Ask local AI sends the question, retrieved excerpts and recent context to the local Ollama generate endpoint at 127.0.0.1 port 11434. Use only a permitted, locally installed model. The default tag is qwen2.5:7b. To use LM Studio or another loopback Chat Completions server, adapt connectors/lm-studio.example.json into local-model.json beside Engage.pyz. Restart after changes. Set QRM_MODEL before starting the app to select another locally available tag. Ollama and weights are separate. With Ollama installed and authorized for download, use `ollama pull qwen2.5:7b` and start the service if needed. Check that an answer contains a draft and valid source IDs. A notice with excerpts alone means the AI response was unavailable or rejected. Review excerpts independently. A recognized source ID does not prove the statement follows from the source. The assistant cannot call the state transition endpoint. Enter reviewed categories and reasoning in the workflow yourself.

## Local command-line handoff
Run with the server active from this extracted folder. Replace QRA-00001 with the selected record. Intake creates only a signed draft. The export command refuses to overwrite an existing file.

```
python pqims_client.py import example-intake.json
python pqims_client.py list
python pqims_client.py search QRA-00001
python pqims_client.py chat QRA-00001
python pqims_client.py export QRA-00001
python pqims_client.py replay
```

## دليل مختصر
فك الضغط وشغّل Start.cmd على Windows بعد تثبيت Python. ستجد كلمات المرور العشوائية في ملف Training-accounts.txt داخل مجلد PQIMS-Engage-1.1 في مجلد المستخدم. ابدأ بحساب reviewer واضغط Fill synthetic example في كل مرحلة حتى التحقق من الضوابط. أرسل الحالة للمراجعة ثم سجّل الخروج وادخل بحساب manager. بعد التوقيع التدريبي عد إلى reviewer لاستكمال المعرفة وتسجيل إشارة جديدة. الواجهة الأساسية بالإنجليزية وتدعم إدخال النص العربي. لا تستخدم بيانات حقيقية أو تعتمد هذه النسخة لاتخاذ قرار إفراج.
