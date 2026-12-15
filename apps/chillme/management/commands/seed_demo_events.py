from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.chillme.models import (
    Club, ClubMembership, ClubMessage, ClubMonthlyAward, ClubPost,
    Event, Registration, Tag,
)


class Command(BaseCommand):
    help = "新增期末展示用活動資料；可重複執行且不會刪除既有資料。"

    def handle(self, *args, **options):
        user_model = get_user_model()
        owner = user_model.objects.order_by("id").first()
        if owner is None:
            owner = user_model.objects.create_user(
                username="demo_organizer", password=None, email="demo@chillme.party"
            )

        participants = []
        for number, (username, label) in enumerate([
            ("demo_mina", "Mina"), ("demo_wei", "阿維"), ("demo_joy", "小喬"),
            ("demo_ken", "阿肯"), ("demo_lulu", "露露"), ("demo_ian", "小安"),
        ], start=1):
            user, _ = user_model.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@example.com"},
            )
            participants.append((user, label))
        for number in range(7, 25):
            username = f"demo_friend_{number:02d}"
            user, _ = user_model.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@example.com"},
            )
            participants.append((user, f"團友 {number}"))

        tags = {name: Tag.objects.get_or_create(name=name)[0] for name in [
            "戶外", "運動", "美食", "桌遊", "學習", "攝影", "社交", "旅行", "音樂",
        ]}
        now = timezone.now()
        events = [
            {
                "code": "DEMO001", "name": "大稻埕河畔野餐與底片交換", "days": 1,
                "location": "台北市大稻埕碼頭", "region_type": "taiwan", "region_city": "台北市", "region_district": "大同區",
                "capacity": 12, "tags": ["戶外", "美食", "攝影"], "count": 7,
                "description": "帶一樣想分享的食物，傍晚一起看河景，也可以交換底片相機拍到的照片。",
            },
            {
                "code": "DEMO002", "name": "新竹週末桌遊新手局", "days": 2,
                "location": "新竹市東區共享空間", "region_type": "taiwan", "region_city": "新竹市", "region_district": "東區",
                "capacity": 8, "tags": ["桌遊", "社交"], "count": 5,
                "description": "不用會玩！從規則簡單、好聊天的桌遊開始，歡迎一個人來。",
            },
            {
                "code": "DEMO003", "name": "台中勤美散步找好吃的", "days": 3,
                "location": "台中市勤美誠品綠園道", "region_type": "taiwan", "region_city": "台中市", "region_district": "西區",
                "capacity": 10, "tags": ["美食", "社交"], "count": 9,
                "description": "從市集開始，走到草悟道，大家各自推薦一間口袋名單。",
            },
            {
                "code": "DEMO004", "name": "阿里山日出健行團", "days": 5,
                "location": "嘉義縣阿里山森林遊樂區", "region_type": "taiwan", "region_city": "嘉義縣", "region_district": "阿里山鄉",
                "capacity": 15, "tags": ["戶外", "運動", "旅行"], "count": 11,
                "requires_approval": True,
                "description": "凌晨集合、一起看日出。請確認自己能完成約 4 小時步行。",
            },
            {
                "code": "DEMO005", "name": "高雄駁二夜拍練習", "days": 7,
                "location": "高雄市駁二藝術特區", "region_type": "taiwan", "region_city": "高雄市", "region_district": "鹽埕區",
                "capacity": 10, "tags": ["攝影", "戶外"], "count": 4,
                "description": "有手機就能參加，分享夜景與人像構圖的小技巧。",
            },
            {
                "code": "DEMO006", "name": "花蓮海邊淨灘小旅行", "days": 10,
                "location": "花蓮縣七星潭", "region_type": "taiwan", "region_city": "花蓮縣", "region_district": "新城鄉",
                "capacity": 20, "tags": ["戶外", "旅行", "社交"], "count": 14,
                "description": "上午淨灘，下午自由散步看海；請自備水壺與防曬。",
            },
            {
                "code": "DEMO007", "name": "澎湖跨年企劃線上說明會", "days": 4,
                "location": "Google Meet", "region_type": "online", "region_city": "線上", "region_district": "Google Meet",
                "capacity": 30, "tags": ["旅行", "社交"], "count": 18,
                "description": "先在線上認識旅伴，一起討論行程、預算和交通。",
            },
            {
                "code": "DEMO008", "name": "東京咖啡店巡禮同行", "days": 20,
                "location": "日本東京都澀谷區", "region_type": "overseas", "region_city": "日本", "region_district": "東京都",
                "capacity": 6, "tags": ["旅行", "美食", "攝影"], "count": 3,
                "description": "春假自由行找同行夥伴，行程仍可一起討論調整。",
            },
            {
                "code": "DEMO009", "name": "Python 資料分析讀書會", "days": 8,
                "location": "Discord 線上語音", "region_type": "online", "region_city": "線上", "region_district": "Discord",
                "capacity": 25, "tags": ["學習", "社交"], "count": 16,
                "description": "每週選一個小題目實作，適合剛開始接觸資料分析的人。",
            },
            {
                "code": "DEMO010", "name": "冬日草嶺古道健走", "days": -5,
                "location": "新北市福隆車站", "region_type": "taiwan", "region_city": "新北市", "region_district": "貢寮區",
                "capacity": 18, "tags": ["戶外", "運動"], "count": 12,
                "description": "已結束：保留作為活動紀錄與回憶照片展示。",
            },
            {
                "code": "DEMO011", "name": "台中爵士音樂節散步", "days": -12,
                "location": "台中市市民廣場", "region_type": "taiwan", "region_city": "台中市", "region_district": "西區",
                "capacity": 15, "tags": ["音樂", "戶外", "社交"], "count": 10,
                "description": "已結束：傍晚聽音樂、一起吃晚餐的週末小聚。",
            },
            {
                "code": "DEMO012", "name": "台南古蹟攝影散策", "days": -20,
                "location": "台南市赤崁樓", "region_type": "taiwan", "region_city": "台南市", "region_district": "中西區",
                "capacity": 10, "tags": ["攝影", "戶外"], "count": 8,
                "description": "已結束：用手機與相機記錄巷弄裡的光影。",
            },
            {
                "code": "DEMO013", "name": "花蓮七星潭晨間慢跑", "days": -8,
                "location": "花蓮縣七星潭風景區", "region_type": "taiwan", "region_city": "花蓮縣", "region_district": "新城鄉",
                "capacity": 12, "tags": ["運動", "戶外"], "count": 6,
                "description": "已結束：一起迎著海風慢跑，活動後分享早餐。",
            },
            {
                "code": "DEMO014", "name": "東京旅遊行前線上交流", "days": -15,
                "location": "Google Meet", "region_type": "online", "region_city": "線上", "region_district": "Google Meet",
                "capacity": 20, "tags": ["旅行", "社交"], "count": 17,
                "description": "已結束：交換日本自由行的交通、住宿與餐廳清單。",
            },
        ]

        created = 0
        for index, data in enumerate(events):
            code = data.pop("code")
            days = data.pop("days")
            tag_names = data.pop("tags")
            registration_count = data.pop("count")
            event_at = now + timedelta(days=days, hours=10 + index % 5)
            event, was_created = Event.objects.update_or_create(
                code=code,
                defaults={**data, "owner": owner, "event_at": event_at},
            )
            event.tags.set([tags[name] for name in tag_names])
            if was_created:
                created += 1
            for participant, label in participants[:registration_count]:
                Registration.objects.get_or_create(
                    event=event, user=participant,
                    defaults={"participant_name": label, "status": Registration.Status.ACTIVE},
                )

        club_definitions = [
            ("週末桌遊研究社", "從新手局到策略桌遊，週末固定一起玩，也一起認識新朋友。", 0, "本週六桌遊新手局開放報名，歡迎帶朋友一起來！", "有人想玩阿瓦隆或矮人礦坑嗎？"),
            ("城市散步俱樂部", "用散步認識巷弄、咖啡店和城市裡的小故事。", 1, "下次散步會走大稻埕，記得穿好走的鞋。", "我已經把幾間想去的咖啡店存好了。"),
            ("一起出發旅行團", "把想去的地方變成真的旅程，從行前規劃開始找旅伴。", 2, "東京行前交流會已排上，先來聊聊想去的景點吧。", "我可以分享上次去東京的交通筆記！"),
            ("鏡頭下的日常", "手機或相機都歡迎，用影像交換生活中的好風景。", 3, "本月主題是夜景，歡迎上傳你的練習作品。", "駁二的黃昏光線真的很漂亮。"),
        ]
        clubs_created = 0
        for club_index, (name, description, leader_index, announcement, message) in enumerate(club_definitions):
            leader = participants[leader_index][0]
            club, was_created = Club.objects.get_or_create(
                name=name,
                defaults={"description": description, "leader": leader},
            )
            if was_created:
                clubs_created += 1
            elif club.description != description:
                club.description = description
                club.save(update_fields=["description"])
            ClubMembership.objects.get_or_create(
                club=club, user=leader,
                defaults={"status": ClubMembership.Status.ACTIVE},
            )
            for member, _label in participants[club_index + 1:club_index + 6]:
                ClubMembership.objects.get_or_create(
                    club=club, user=member,
                    defaults={"status": ClubMembership.Status.ACTIVE},
                )
            ClubPost.objects.get_or_create(
                club=club, title="團長公告｜本月集合", defaults={"author": leader, "content": announcement, "is_announcement": True},
            )
            ClubMessage.objects.get_or_create(
                club=club, author=leader, content=message,
            )
            for rank, (member, _label) in enumerate(participants[club_index:club_index + 3], start=1):
                ClubMonthlyAward.objects.get_or_create(
                    club=club, user=member, month=timezone.localdate().replace(day=1),
                    defaults={"rank": rank, "points": 140 - rank * 18},
                )
            event_code = f"DEMOCLUB{club_index + 1}"
            club_event, _ = Event.objects.update_or_create(
                code=event_code,
                defaults={
                    "name": f"{name}｜本月同好聚", "owner": leader, "club": club,
                    "description": f"俱樂部專屬活動：{description}",
                    "event_at": now + timedelta(days=club_index + 2, hours=19),
                    "location": "俱樂部公告集合點", "region_type": Event.RegionType.TAIWAN,
                    "region_city": "台北市", "region_district": "大安區", "capacity": 12,
                },
            )
            club_event.tags.set([tags["社交"], tags[["桌遊", "戶外", "旅行", "攝影"][club_index]]])

        self.stdout.write(self.style.SUCCESS(
            f"Demo content is ready: {len(events)} public activities ({created} new), {len(club_definitions)} clubs ({clubs_created} new)."
        ))
