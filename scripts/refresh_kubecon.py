"""Refresh the embedded KubeCon dashboard data from a Sessionize schedule export."""

import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlsplit

DASHBOARD = Path(__file__).resolve().parents[1] / "docs/kubecon-eu-2027-dashboard/index.html"
EVENT = "https://kubecon-cloudnativecon-europe-2027.sessionize.com"
ALIAS = {'Akamai Cloud': 'Akamai',
 'Akamai Technologies': 'Akamai',
 'Amadeus Labs': 'Amadeus',
 'Amazon Web Services': 'AWS',
 'Applied Computing Research Labs, LLC': 'Applied Computing Research Labs',
 'Aumovio SE': 'Aumovio',
 'Bloomberg LP': 'Bloomberg',
 'CyberAgent, Inc.': 'CyberAgent',
 'Dynamia': 'Dynamia.ai',
 'Ederea': 'Edera',
 'Ericsson Software Technology': 'Ericsson',
 'Freelancer': 'Independent',
 'Fujitsu Limited': 'Fujitsu',
 'Google Cloud': 'Google',
 'Heroku/Salesforce': 'Salesforce',
 'Hitachi, Ltd.': 'Hitachi',
 'Huawei Technologies Co., Ltd.': 'Huawei',
 'IBM Research': 'IBM',
 'Independent Open Source Contributor': 'Independent',
 'Isovalent @ Cisco': 'Isovalent (Cisco)',
 'Isovalent at Cisco': 'Isovalent (Cisco)',
 'LayerX, Inc': 'LayerX',
 'Merck & Co, Inc.': 'Merck & Co',
 'Meta Platforms, Inc.': 'Meta',
 'Ministery of Defense': 'Ministry of Defense',
 'Mirantis Inc.': 'Mirantis',
 'NTT, Inc.': 'NTT',
 'No affiliation': 'Independent',
 'Pagerduty': 'PagerDuty',
 'Phancy Group Co., Ltd.': 'Phancy Group',
 'Preferred Networks, Inc.': 'Preferred Networks',
 'RBC Capital Markets': 'RBC',
 'Royal Bank of Canada (RBC)': 'RBC',
 'SAKURA internet Inc.': 'SAKURA internet',
 'Senior Technical Product Manager @Groupon': 'Groupon',
 'Sixt SE': 'Sixt',
 'Splunk, a Cisco Company': 'Splunk (Cisco)',
 'Tchibo GmbH': 'Tchibo',
 'Tetrate.io': 'Tetrate',
 'The Lego Group': 'LEGO Group',
 'VMware by Broadcom': 'Broadcom',
 'VSHN AG': 'VSHN',
 'Wiz/Google': 'Wiz (Google)',
 'Zalando SE': 'Zalando',
 'codecentric AG': 'codecentric'}
FROM_TAG = {'Andy Anderson': 'IBM',
 'Jared Watts': 'Upbound',
 'Junhao Zou': 'Independent',
 'LungChih Tung': 'Crusoe',
 'Yuta Nagai': 'Unknown'}


def dashboard_data(schedule):
    company_question = next(q["id"] for q in schedule["questions"] if q["question"] == "Company")
    categories = {item["id"]: (category["title"], item["name"])
                  for category in schedule["categories"] for item in category["items"]}
    rooms = {room["id"]: room["name"] for room in schedule["rooms"]}
    people = {}
    profiles = {}
    for person in schedule["speakers"]:
        name = person["fullName"]
        answers = {a["questionId"]: a["answerValue"] for a in person["questionAnswers"]}
        raw = (answers.get(company_question) or "").strip()
        company = ALIAS.get(raw, raw) if raw else FROM_TAG.get(name, "Unknown")
        speaker_id = person["id"]
        people[speaker_id] = dict(speaker=name, company=company, company_as_entered=raw)
        profile = EVENT + "/speaker/" + quote(speaker_id, safe="")
        for link in person["links"]:
            if link["linkType"] == "Sessionize":
                parsed = urlsplit(link["url"])
                if parsed.scheme == "https" and parsed.netloc == "sessionize.com":
                    profile = link["url"]
                    break
        profiles[speaker_id] = [name, profile]

    talks = []
    affiliations = []
    for session in schedule["sessions"]:
        ids = session["speakers"]
        if session["status"] != "Accepted" or not ids:
            continue
        tags = dict(categories[item] for item in session["categoryItems"])
        track = re.sub(r"^[^\w]+\s*", "", tags.get("All Sessions", "Unassigned")).strip()
        start = datetime.fromisoformat(session["startsAt"])
        end = datetime.fromisoformat(session["endsAt"])
        if end <= start:
            raise ValueError(f"Invalid time range for session {session['id']}")
        companies = Counter(people[i]["company"] for i in ids)
        day = start.date().isoformat()
        end_user = "Yes" if "End User Programming" in tags else "No"
        talk = dict(id=str(session["id"]), title=session["title"].strip(), track=track,
                    day=day, start=start.strftime("%H:%M"), end=end.strftime("%H:%M"),
                    room=rooms[session["roomId"]], level=tags.get("Audience Level", ""),
                    end_user=end_user, n_speakers=str(len(ids)),
                    speakers="; ".join(people[i]["speaker"] for i in ids),
                    companies="; ".join(companies), n_companies=str(len(companies)),
                    speaker_links=[profiles[i] for i in ids])
        if end.date() != start.date():
            talk["end_day"] = end.date().isoformat()
        talks.append(talk)
        for company, count in companies.items():
            affiliations.append(dict(session_id=talk["id"], company=company, track=track,
                                     speakers=str(count), day=day, end_user=end_user))
    if not talks or len({t["id"] for t in talks}) != len(talks):
        raise ValueError("Expected a nonempty schedule with unique talk IDs")
    return dict(sessions=talks, session_companies=affiliations, speakers=list(people.values()))


def refresh(source):
    data = dashboard_data(json.loads(source.read_text()))
    html = DASHBOARD.read_text()
    marker = '\n<script type="application/json" id="kc-data">'
    if html.count(marker) != 1:
        raise ValueError("Expected one embedded schedule")
    start = html.index(marker) + len(marker)
    end = html.index("</script>", start)
    print(f"Loaded {len(data['sessions'])} talks and {len(data['speakers'])} speakers")
    if data != json.loads(html[start:end]):
        payload = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
        DASHBOARD.write_text(html[:start] + payload + html[end:])


if __name__ == "__main__":
    refresh(Path(sys.argv[1]))
