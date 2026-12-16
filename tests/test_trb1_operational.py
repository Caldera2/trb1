"""Offline adversarial coverage. No consent, broker sessions or order APIs."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import trb1_calendar as cal
import trb1_forward_collect as collect
import trb1_forward_control as control
import trb1_forward_plan as plans
import trb1_forward_report as report
import trb1_notices as news
import test_trb1_calendar as calendar_cases
from test_trb1_forward_plan import generation_plan

UTC = timezone.utc
START = datetime(2026,12,16,4,tzinfo=UTC)
NOW = START+timedelta(hours=8)
FINAL, TOKEN = "a"*64, "c"*64


def bound():
    return dict(run_id="test-run-01",demo_login=123456,server=plans.SERVER,
                calendar_policy_binding_sha256="b"*64,
                start_utc=START.isoformat(),end_utc=(START+timedelta(days=180)).isoformat(),
                absolute_deadline_utc=(START+timedelta(days=180)).isoformat(),
                _final_approval_sha256=FINAL,_lease_approval_sha256=TOKEN,
                artifact_generation_plan_sha256=TOKEN)


def decision(**kwargs):
    evidence = calendar_cases.RollingCalendarTest().evidence(NOW,broker_date=NOW.date().isoformat(),**kwargs)
    return cal.evaluate_day(evidence,expected_run="test-run-01",expected_login=123456,
                            approval_sha256=FINAL,policy_sha256="b"*64,now=NOW)


class Operational(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = bound()
        self.magic = plans.run_magics(self.plan["run_id"])["EURUSD"]
        self.account = NS(login=123456,server=plans.SERVER,currency="USD",equity=1000.,balance=1000.,
                          margin=50.,margin_initial=20.,margin_free=930.)
        self.path = self.root/"margin_reservation.txt"
        self.journal = self.root/"calendar_journal.jsonl"

    def write(self, **changes):
        row = dict(run=self.plan["run_id"],login=123456,server=plans.SERVER,token=TOKEN,
                   amount="1.07000000",symbol="EURUSD",magic=self.magic,setup=123,epoch=int(NOW.timestamp()))
        row.update(changes)
        payload = "|".join(map(str,row.values())).encode()
        self.path.write_bytes(payload+b"|"+sha256(payload).hexdigest().encode()+b"\r\n")

    def snapshot(self,positions=(),orders=()):
        with patch.object(control.time,"time",return_value=NOW.timestamp()):
            return control.capital_margin_snapshot(self.account,positions,orders,self.plan,FINAL,self.root)

    def test_distinct_runtime_and_private_digests(self):
        self.write()
        self.assertEqual(self.snapshot()["used_margin_including_unresolved"],71.07)
        self.assertEqual(self.snapshot()["unresolved_local_request_reservation"],1.07)
        self.assertTrue(self.path.exists())
        with self.assertRaises(ValueError):
            plans.runtime_identity(self.plan,TOKEN)
        for proof in (FINAL,"d"*64,"",TOKEN.upper()):
            self.write(token=proof)
            with self.assertRaises(ValueError):
                self.snapshot()

    def test_unknown_identity_and_corruption_remain_unresolved(self):
        for change in (dict(login=9),dict(run="other"),dict(magic=12),dict(server="other"),
                       dict(setup=0),dict(symbol="USDJPY"),dict(epoch=0),dict(amount="NaN"),
                       dict(amount="0.00000000"),dict(setup="1.2"),dict(epoch=2**60)):
            self.write(**change)
            with self.assertRaises(ValueError):
                self.snapshot()
            self.assertTrue(self.path.exists())
        self.write()
        for raw in [self.path.read_bytes().replace(b"1.07",b"1.09"),b"truncated",b"",b"bad\n"]:
            self.path.write_bytes(raw)
            with self.assertRaises(ValueError):
                self.snapshot()
            self.assertEqual(self.path.read_bytes(),raw)

    def test_account_boundary_and_concurrent_admission(self):
        self.write(amount="31.00000000")
        self.assertTrue(self.snapshot()["over_allocated"])
        self.assertEqual(self.snapshot()["available_margin_budget"],0)
        (self.root/"margin_reservation.txt.99.partial").touch()
        with self.assertRaisesRegex(ValueError,"Unfinished"):
            self.snapshot()
        with control.supervisor_lock(self.root/"lock"):
            with self.assertRaises(ValueError), control.supervisor_lock(self.root/"lock"):
                self.fail("second owner")

    def test_pending_and_recovered_position_count_only_once(self):
        self.write()
        base=dict(symbol="EURUSD",magic=self.magic,sl=1.,tp=1.3,price_open=1.1,comment="ORB|0|20261209|V123")
        with patch.object(control,"buffered_inventory_risk",return_value=0.5):
            for pos,orders in (([NS(**base,volume=.01,type=0)],[]),
                               ([],[NS(**base,volume_current=.01,type=2)])):
                control.verify_owned_inventory(pos,orders,plans.run_magics(self.plan["run_id"]),1000.)
                self.assertEqual(self.snapshot(pos,orders)["used_margin_including_unresolved"],70)
                self.assertTrue(self.path.exists())
                (pos+orders)[0].comment += "4"
                with self.assertRaisesRegex(ValueError,"setup"):
                    self.snapshot(pos,orders)

    def test_rolling_reporting_rechecks_identity_chain_and_progress(self):
        row=cal.append_hash_chained(self.journal,decision())
        self.plan.update(_calendar_journal=self.journal)
        data=collect.aggregate(self.root,self.plan,NS(positions_get=lambda:(),orders_get=lambda:()),
                               self.account,NOW,FINAL)
        result=report.build_dataset(data,"headway_demo",self.plan,NOW)
        self.assertEqual(result["calendar_progress"]["count"],1)
        self.assertEqual(result["summary"]["net"],None)
        self.assertIn("Missing or stale",report.render_html(result))
        for mutation in (dict(demo_login=0),dict(broker_dates=["2026-12-10"]),dict(calendar_progress={}),
                         dict(calendar_decisions=[row|{"offset_minutes":180}]),dict(calendar_decisions=[])):
            with self.assertRaises(ValueError):
                report.build_dataset(data|mutation,"headway_demo",self.plan,NOW)

    def test_rehashed_invalid_decisions_refused(self):
        for mutation in (dict(server="other"),dict(approval_sha256=TOKEN),dict(broker_date="2026-12-10"),
                         dict(run_id="other"),dict(policy_sha256="c"*64),dict(offset_minutes=1000),
                         dict(counted_toward_90_day_objective=False),dict(excluded_confirmed_full_closure=True),
                         dict(offset_verified=False),dict(decided_utc=(NOW+timedelta(hours=1)).isoformat())):
            row=decision()|mutation|dict(previous_sha256=cal.GENESIS)
            with self.assertRaises(ValueError):
                cal.verified_calendar([row|dict(record_sha256=cal.canonical_hash(row))],self.plan,FINAL,NOW)

    def test_intraday_exact_binding_and_retired_run(self):
        plan=generation_plan()|dict(run_id="trb1fd-20261209T0400",start_utc="2026-12-09T04:00:00Z",
                  end_utc="2027-06-07T04:00:00Z",absolute_deadline_utc="2027-06-07T04:00:00Z")
        plans.validate_calendar_plan(plan)
        for changes in (dict(start_utc="2026-12-09T04:01:00Z"),dict(status="approved"),
                        dict(run_id="trb1fd-20261216T0400"),dict(end_utc="2027-06-08T04:00:00Z")):
            with self.assertRaises(ValueError):
                plans.validate_calendar_plan(plan|changes)

    def test_partial_first_day_reviews_and_deadline(self):
        def progress(when,rows=()):
            return cal.calendar_progress(start_utc=START,deadline_utc=START+timedelta(days=180),
                                         now=when,decisions=rows)
        self.assertEqual(progress(START-timedelta(seconds=1))["count"],0)
        self.assertEqual(progress(START)["count"],1)
        for days in (29,30,59,60,89,90):
            d=START
            while progress(d)["count"]<days:
                d+=timedelta(days=1)
            self.assertEqual(progress(d)["day_30_review_due"],days>=30)
            self.assertEqual(progress(d)["day_60_review_due"],days>=60)
        excluded=[dict(broker_date=(START+timedelta(days=i)).date().isoformat(),
                       excluded_confirmed_full_closure=True) for i in range(120)]
        self.assertEqual(progress(START+timedelta(days=180),excluded)["status"],"deadline_incomplete")

    def test_restricted_interface_and_identity_recheck(self):
        verify=Mock()
        broker=collect.ReadOnlyBroker(NS(positions_get=lambda:(),orders_get=lambda:(),
            order_send=Mock(),login=Mock(),history_deals_get=Mock()),verify,no_send=True)
        self.assertEqual(broker.orders_get(),())
        self.assertEqual(verify.call_count,2)
        for name in ("login","initialize","order_send","history_deals_get","order_modify","shutdown"):
            self.assertFalse(hasattr(broker,name))
        verify.side_effect=collect.CollectionError("foreign")
        with self.assertRaises(collect.CollectionError):
            broker.positions_get()

    def test_synthetic_deal_reconciliation_and_duplicate(self):
        ms=int((NOW+timedelta(hours=1)).timestamp()*1000)
        order=NS(ticket=42,symbol="EURUSD",magic=self.magic,comment="ORB|0|20261209|V123",
                 position_id=77,sl=1.0,tp=1.3)
        deals=[NS(position_id=77,symbol="EURUSD",time_msc=ms+i*5000,ticket=i+50,order=42+i,
                  type=i,entry=i,magic=self.magic,price=1.1+i*.1,volume=.01,commission=-.03,
                  swap=0,fee=0,profit=2*i) for i in (0,1)]
        api=NS(history_orders_get=lambda ticket:[order],history_deals_get=lambda position:deals,
               DEAL_TYPE_BUY=0,DEAL_TYPE_SELL=1,DEAL_ENTRY_IN=0,DEAL_ENTRY_OUT=1,DEAL_REASON_SL=4,DEAL_REASON_TP=5)
        row=dict(position="77",order="42",magic=str(self.magic),symbol="EURUSD",strategy="FVG",regime="trend",
                 session_id="A",direction="1",setup="123",stop="1.0",target="1.3",volume=".01",opened_msc=str(ms),
                 closed_msc=str(ms+5000),initial_risk="1",planned_entry="1.1",slippage_points="0",exit_reason="target")
        clock=collect.Clock(START,NOW,NOW,{"2026-12-16":120})
        trade,cash=collect.reconcile_position(api,row,clock,set(),{})
        self.assertEqual(len(cash),2)
        self.assertAlmostEqual(float(trade["net"]),1.94)
        deals.append(deals[-1])
        with self.assertRaises(collect.CollectionError):
            collect.reconcile_position(api,row,clock,set(),{})

    def test_notice_mismatch_withdraws_lease_until_review(self):
        row=cal.append_hash_chained(self.journal,decision())
        control.atomic(self.root/"calendar_authorization.json",row)
        for observed in (dict(verified=False),dict(verified=True,content_sha256="e"*64,
                    retrieved_utc=NOW.isoformat(),fingerprint_version=news.VERSION)):
            for file in ("lease.txt","calendar_EURUSD.txt"):
                (self.root/file).touch()
            with patch.object(control,"headway_notice_snapshot",return_value=observed):
                control.refresh_calendar_leases(self.root,self.plan,FINAL,now=NOW)
            self.assertFalse((self.root/"lease.txt").exists())
            self.assertFalse((self.root/"calendar_EURUSD.txt").exists())
        self.assertTrue((self.root/"notice_review_required.json").exists())


class Notices(unittest.TestCase):
    def example(self,shell="",hour="21:15",n=13,blank=False,day="November 27",title="Notice"):
        def read(url):
            if url==news.INDEX:
                main="<h1>Company</h1>"+"".join(
                    f'<article><h5><a href="/company-news/item-{i}/">{title}</a></h5>01.11.25</article>' for i in range(n))
            else:
                main=(f'<article><h1>{title}</h1><time>01.11.2025</time><div class="article-content">'
                      f'<table><tr><th>Date</th><th>Hours</th></tr><tr><td>{day}</td><td>Metals {hour}</td></tr>'
                      '</table></div></article>')
                if blank:
                    main=main.replace("</article>","")
            return f'<html><head><link rel="canonical" href="{url}">{shell}</head><main>{main}</main></html>'.encode()
        return news.snapshot(read)

    def test_presentation_variation_and_schedule_changes(self):
        base=self.example()
        varied=self.example(shell='<link rel="preload" href="/logo.svg"><script>1</script>')
        self.assertNotEqual(base["page_sha256"],varied["page_sha256"])
        self.assertEqual(base["content_sha256"],varied["content_sha256"])
        for updated in (self.example(hour="20:00"),self.example(day="Holiday"),self.example(n=14),
                        self.example(title="Revised")):
            self.assertNotEqual(base["content_sha256"],updated["content_sha256"])

    def test_removed_incomplete_malformed(self):
        for args in (dict(n=12),dict(blank=True),dict(title="")):
            with self.assertRaises(ValueError):
                self.example(**args)
        with self.assertRaises(ValueError):
            news.snapshot(lambda url:b"<html></html>")

    def test_network_redirect_and_stale(self):
        with self.assertRaises(ValueError):
            news.NoRedirect().redirect_request(None)
        with patch.object(control,"fetch_notices",side_effect=TimeoutError):
            self.assertFalse(control.headway_notice_snapshot(force=True)["verified"])
        with patch.object(news,"build_opener") as opener:
            response=opener.return_value.open.return_value.__enter__.return_value
            response.status=200
            response.geturl.return_value=news.INDEX
            response.headers.get_content_type.return_value="text/html"
            response.headers.__getitem__.return_value="Wed, 09 Dec 2020 12:00:00 GMT"
            response.headers.get.side_effect=lambda key,default:default
            response.read.return_value=b"<html></html>"
            with self.assertRaisesRegex(ValueError,"Stale"):
                news.fetch(news.INDEX)
