#[derive(Debug, PartialEq)]
pub struct Layout { pub quote_left:i32, pub quote_right:i32, pub list_left:i32, pub list_right:i32 }

pub fn layout(list_left:i32,list_right:i32,boundary:i32,width:i32,inset:i32,left:bool)->Option<Layout>{
    if width<=0 || list_right-list_left<width+150 || boundary<list_right{return None}
    let quote_left=if left{(list_left+inset).min(list_right-width-150)}else{(boundary-inset-width).max(list_left+150)};
    let quote_right=quote_left+width;
    Some(Layout{quote_left,quote_right,list_left:if left{quote_right.max(list_left)}else{list_left},list_right:if left{list_right}else{quote_left.min(list_right)}})
}
#[cfg(test)]mod tests{
    use super::*;
    #[test]fn closes_system_gap_without_overlapping_weather(){let p=layout(440,1420,1468,224,0,false).unwrap();assert_eq!(p.quote_right,1468);assert_eq!(p.list_right,p.quote_left);assert_eq!(p.quote_left,1244);}
    #[test]fn inset_and_left_layout_reserve_space(){let p=layout(440,1420,1468,224,20,false).unwrap();assert_eq!(p.quote_right,1448);let p=layout(440,1420,1468,224,12,true).unwrap();assert_eq!(p.quote_left,452);assert_eq!(p.list_left,676);assert_eq!(p.list_right,1420);}
    #[test]fn refuses_insufficient_space(){assert!(layout(440,700,720,224,0,false).is_none());}
    #[test]fn variable_width_keeps_the_right_edge(){
        let with=layout(440,1420,1468,140,0,false).unwrap();let without=layout(440,1420,1468,111,0,false).unwrap();
        assert_eq!(with.quote_right,without.quote_right);assert_eq!(without.quote_left-with.quote_left,29);
    }
    #[test]fn wide_unread_counts_reserve_badge_space(){assert!(alarm_width(12)>alarm_width(1));assert!(alarm_width(100)>alarm_width(12));assert!(standard_width(224,7,100)>224);}
}
pub fn price_width(digits:usize)->i32{(digits.clamp(6,12) as i32*11+4).max(70)}
pub fn alarm_width(unread:u64)->i32{if unread>99{30}else if unread>9{26}else{24}}
pub const CONTENT_GAP:f32=5.;
pub fn standard_width(requested:i64,digits:usize,unread:u64)->i32{(requested.clamp(224,280) as i32).max(224+price_width(digits)-70+alarm_width(unread)-24)}
