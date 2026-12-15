use serde::{Serialize,Deserialize};
use std::collections::HashMap;
use crate::market::Quote;
fn yes()->bool{true}
#[derive(Clone,Debug,PartialEq,Serialize,Deserialize)]
#[serde(rename_all="camelCase")]
pub struct Rule {
    pub id:String,pub bank_id:String,pub side:String,pub direction:String,pub value:f64,pub enabled:bool,
    #[serde(default)]pub triggered:bool,
    #[serde(default)]pub immediate:bool,
    #[serde(default)]pub one_shot:bool,
    #[serde(default="yes")]pub desktop:bool,
    #[serde(default="yes")]pub sound:bool,
}
pub fn validate(rules:&[Rule])->Result<(),String>{
    if rules.len()>200{return Err("最多支持200条提醒".into())}
    let mut ids=std::collections::HashSet::new();
    for r in rules {
        if !ids.insert(&r.id)||r.id.len()>100||r.id.is_empty()||!crate::market::BANKS.iter().any(|b|b.0==r.bank_id)||!["buy","sell"].contains(&r.side.as_str())||!["above","below"].contains(&r.direction.as_str())||!r.value.is_finite()||r.value<0.01||r.value>100000.{return Err("提醒规则参数无效".into())}
    }Ok(())
}
#[derive(Default,Clone,Serialize,Deserialize)]
struct State {inside:bool,last_time:i64,last_fire:i64,completed:bool}
#[derive(Default,Clone,Serialize,Deserialize)]
pub struct Tracker {states:HashMap<String,State>}
impl Tracker {
    pub fn reconcile(&mut self,old:&[Rule],next:&[Rule]){
        self.states.retain(|id,_|next.iter().any(|r|r.id==*id&&old.iter().any(|p|p.id==r.id && p.bank_id==r.bank_id && p.side==r.side && p.direction==r.direction && p.value==r.value && p.enabled==r.enabled)));
    }
    pub fn check(&mut self,r:&Rule,q:&Quote,time:i64)->bool{
        if !r.enabled||r.bank_id!=q.bank_id||!q.fresh(time){return false}
        let price=((if r.side=="sell"{q.sell}else{q.buy})*100.).round() as i64;
        let target=(r.value*100.).round() as i64;
        let hit=if r.direction=="below"{price<=target}else{price>=target};
        let state=self.states.entry(r.id.clone()).or_default();
        if state.completed||q.timestamp<=state.last_time{return false}
        let first=state.last_time==0;
        let fire=hit&&((first&&r.immediate)||(!first&&!state.inside))&&(state.last_fire==0||time-state.last_fire>=60_000);
        state.inside=hit;state.last_time=q.timestamp;
        if fire {state.last_fire=time;state.completed=r.one_shot;}fire
    }
}
// Optional transports share this port; delivery never participates in quote sampling.
pub trait NotificationChannel {fn name(&self)->&'static str;fn deliver(&self,title:&str,body:&str)->Result<(),String>;}

#[cfg(test)]mod tests {
    use super::*;
    fn rule()->Rule{serde_json::from_value(serde_json::json!({"id":"a","bankId":"cgb","side":"sell","direction":"below","value":770.,"enabled":true})).unwrap()}
    fn quote(price:f64,time:i64)->Quote{Quote{bank_id:"cgb".into(),buy:800.,sell:price,previous:800.,sell_previous:790.,timestamp:time,received_at:time}}
    #[test]fn crossing_duplicates_stale_and_cooldown(){
        let mut t=Tracker::default();let r=rule();let n=1796086800000;
        assert!(!t.check(&r,&quote(769.,n),n));
        assert!(!t.check(&r,&quote(771.,n+5000),n+5000));
        assert!(t.check(&r,&quote(770.,n+10000),n+10000));
        assert!(!t.check(&r,&quote(770.,n+10000),n+10000));
        assert!(!t.check(&r,&quote(771.,n+15000),n+15000));
        assert!(!t.check(&r,&quote(769.,n+20000),n+20000));
        assert!(!t.check(&r,&quote(771.,n+70000),n+70000));
        assert!(t.check(&r,&quote(769.,n+75000),n+75000));
        assert!(!t.check(&r,&quote(771.,n+80000),n+300000));
    }
    #[test]fn immediate_once_persists_and_other_rule_edits_do_not_rearm(){
        let n=1796086800000;let mut r=rule();r.immediate=true;r.one_shot=true;
        let mut t=Tracker::default();assert!(t.check(&r,&quote(769.,n),n));
        let mut restored:Tracker=serde_json::from_str(&serde_json::to_string(&t).unwrap()).unwrap();
        let mut other=r.clone();other.id="other".into();restored.reconcile(&[r.clone()],&[r.clone(),other]);
        assert!(!restored.check(&r,&quote(771.,n+70000),n+70000));
        assert!(!restored.check(&r,&quote(769.,n+75000),n+75000));
    }
    #[test] fn channel_edits_do_not_reset_crossing(){
        let mut t=Tracker::default();let mut r=rule();r.immediate=true;let n=1796086800000;
        assert!(t.check(&r,&quote(769.,n),n));
        let old=r.clone();r.sound=false;r.desktop=false;
        t.reconcile(&[old],&[r.clone()]);
        assert!(!t.check(&r,&quote(769.,n+70000),n+70000));
    }
    #[test]fn stale_first_quote_does_not_consume_immediate(){let mut r=rule();r.immediate=true;let mut t=Tracker::default();let n=1796086800000;assert!(!t.check(&r,&quote(769.,n),n+130000));assert!(t.check(&r,&quote(769.,n+131000),n+131000));}
}

