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
    #[test]fn alarm_collapses_width_and_keeps_the_right_edge(){
        let with=layout(440,1420,1468,compact_width(6,true),0,false).unwrap();let without=layout(440,1420,1468,compact_width(6,false),0,false).unwrap();
        assert_eq!(with.quote_right,without.quote_right);assert_eq!(without.quote_left-with.quote_left,20);assert_eq!(compact_width(6,false),110);assert!(compact_width(7,false)>compact_width(6,false));
    }
}
pub fn compact_width(digits:usize,alert:bool)->i32{34+(digits.max(6).min(12) as i32*11+10).max(76)+if alert{20}else{0}}
