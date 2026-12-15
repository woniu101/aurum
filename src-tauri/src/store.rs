use rusqlite::{params, Connection};
use serde::{Serialize, de::DeserializeOwned};
use std::path::Path;

pub struct Store(Connection, i64);
impl Store {
    pub fn backup(&self,path:&Path)->Result<(),String>{
        self.0.execute("VACUUM INTO ?1",[path.to_string_lossy().as_ref()]).map_err(|_|"数据库备份失败，已停止更新".to_string())?;Ok(())
    }
    pub fn open(path: &Path) -> Result<Self, String> {
        let db = Connection::open(path).map_err(|e|e.to_string())?;
        db.execute_batch("PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000;
          CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY,value TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS ticks(bank TEXT NOT NULL,time INTEGER NOT NULL,buy REAL NOT NULL,sell REAL NOT NULL,PRIMARY KEY(bank,time));
          CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,time INTEGER NOT NULL,rule TEXT NOT NULL,message TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS bars(bank TEXT NOT NULL,date TEXT NOT NULL,data TEXT NOT NULL,PRIMARY KEY(bank,date));
          CREATE INDEX IF NOT EXISTS ticks_time ON ticks(time);
          PRAGMA user_version=1;").map_err(|e|e.to_string())?;
        Ok(Self(db,0))
    }
    pub fn get<T: DeserializeOwned>(&self,key:&str) -> Option<T> { self.0.query_row("SELECT value FROM kv WHERE key=?1",[key],|r|r.get::<_,String>(0)).ok().and_then(|s|serde_json::from_str(&s).ok()) }
    pub fn set<T:Serialize>(&self,key:&str,value:&T) -> Result<(),String> {
        let data=serde_json::to_string(value).map_err(|e|e.to_string())?;
        self.0.execute("INSERT INTO kv VALUES(?1,?2) ON CONFLICT(key) DO UPDATE SET value=excluded.value",params![key,data]).map_err(|e|e.to_string())?; Ok(())
    }
    pub fn quote(&mut self,q:&crate::market::Quote) -> Result<(),String> {
        self.0.execute("INSERT OR IGNORE INTO ticks VALUES(?1,?2,?3,?4)",params![q.bank_id,q.timestamp,q.buy,q.sell]).map_err(|e|e.to_string())?;
        let now=crate::market::now();
        if now-self.1>3600000 {self.0.execute("DELETE FROM ticks WHERE time < ?1",[now-90*86400000]).map_err(|e|e.to_string())?;self.1=now;}
        Ok(())
    }
    pub fn bars(&mut self,bank:&str,bars:&[crate::market::Bar]) -> Result<(),String> {
        let tx=self.0.transaction().map_err(|e|e.to_string())?;
        for bar in bars { tx.execute("INSERT INTO bars VALUES(?1,?2,?3) ON CONFLICT(bank,date) DO UPDATE SET data=excluded.data",params![bank,bar.date,serde_json::to_string(bar).map_err(|e|e.to_string())?]).map_err(|e|e.to_string())?; }
        tx.commit().map_err(|e|e.to_string())
    }
    // Current history is stored once in alert_events. Remove matching legacy rows
    // in the same transaction so a cleared history cannot reappear on restart.
    pub fn remove_events(&self, retained:&[serde_json::Value], removed:Option<&serde_json::Value>) -> Result<(),String> {
        let tx=self.0.unchecked_transaction().map_err(|e|e.to_string())?;
        if let Some(row)=removed {
            tx.execute("DELETE FROM events WHERE id=(SELECT id FROM events WHERE rule=?1 AND message=?2 AND abs(time-?3)<1000 ORDER BY abs(time-?3) LIMIT 1)",
                params![row["ruleId"].as_str(),row["message"].as_str(),row["time"].as_i64()]).map_err(|e|e.to_string())?;
        } else {
            tx.execute("DELETE FROM events",[]).map_err(|e|e.to_string())?;
        }
        let payload=serde_json::to_string(retained).map_err(|e|e.to_string())?;
        tx.execute("INSERT OR REPLACE INTO kv(key,value) VALUES('alert_events',?1)",[payload]).map_err(|e|e.to_string())?;
        tx.commit().map_err(|e|e.to_string())
    }
    pub fn load_bars(&self,bank:&str)->Result<Vec<crate::market::Bar>,String> {
        let mut stmt=self.0.prepare("SELECT data FROM bars WHERE bank=?1 ORDER BY date").map_err(|e|e.to_string())?;
        let strings=stmt.query_map([bank],|r|r.get::<_,String>(0)).map_err(|e|e.to_string())?;
        strings.map(|r|r.map_err(|e|e.to_string()).and_then(|s|serde_json::from_str(&s).map_err(|e|e.to_string()))).collect()
    }
}

#[cfg(test)] mod tests {
    use super::*;
    #[test] fn update_backup_preserves_preferences_and_refuses_to_overwrite() {
        let db=Store::open(Path::new(":memory:")).unwrap();
        db.set("settings",&serde_json::json!({"bank":"cgb","floating":true})).unwrap();
        let path=std::env::temp_dir().join(format!("aurum-backup-{}-{}.sqlite3",std::process::id(),std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos()));
        db.backup(&path).unwrap();
        let backup=Connection::open(&path).unwrap();
        let value:String=backup.query_row("SELECT value FROM kv WHERE key='settings'",[],|r|r.get(0)).unwrap();
        assert_eq!(serde_json::from_str::<serde_json::Value>(&value).unwrap()["bank"],"cgb");
        assert!(db.backup(&path).is_err());drop(backup);std::fs::remove_file(path).unwrap();
    }
    #[test] fn ticks_deduplicate_and_bars_upsert() {
        let mut db=Store::open(Path::new(":memory:")).unwrap();let time=crate::market::now();
        let q=crate::market::Quote{bank_id:"cgb".into(),buy:779.,sell:775.5,previous:780.,sell_previous:776.5,timestamp:time,received_at:time};
        db.quote(&q).unwrap();db.quote(&q).unwrap();
        assert_eq!(db.0.query_row("SELECT count(*) FROM ticks",[],|r|r.get::<_,i64>(0)).unwrap(),1);
        let mut b=crate::market::Bar{date:"2026-12-01".into(),open:779.,close:780.,high:781.,low:778.,change:1.,weekend:false};
        db.bars("cgb",&[b.clone()]).unwrap();b.close=780.5;db.bars("cgb",&[b]).unwrap();
        let stored=db.load_bars("cgb").unwrap();assert_eq!(stored.len(),1);assert_eq!(stored[0].close,780.5);
        db.set("preference",&serde_json::json!({"bank":"cgb"})).unwrap();
        assert_eq!(db.get::<serde_json::Value>("preference").unwrap()["bank"],"cgb");
    }
}

#[cfg(test)]
mod reminder_history_tests {
    use super::*;
    #[test]
    fn removing_an_event_preserves_other_rules_and_clears_legacy_rows() {
        let db=Store(rusqlite::Connection::open_in_memory().unwrap(),0);
        db.0.execute_batch("CREATE TABLE kv(key TEXT PRIMARY KEY,value TEXT);
          CREATE TABLE events(id INTEGER PRIMARY KEY,time INTEGER,rule TEXT,message TEXT);
          INSERT INTO events VALUES(1,10,'a','x'),(2,10,'b','x');").unwrap();
        let a=serde_json::json!({"ruleId":"a","time":10,"message":"x"});
        let b=serde_json::json!({"ruleId":"b","time":10,"message":"x"});
        db.remove_events(&[b.clone()],Some(&a)).unwrap();
        assert_eq!(db.get::<Vec<serde_json::Value>>("alert_events"),Some(vec![b]));
        assert_eq!(db.0.query_row("SELECT rule FROM events",[],|row|row.get::<_,String>(0)).unwrap(),"b");
        db.remove_events(&[],None).unwrap();
        assert_eq!(db.0.query_row("SELECT count(*) FROM events",[],|row|row.get::<_,i64>(0)).unwrap(),0);
    }
}
