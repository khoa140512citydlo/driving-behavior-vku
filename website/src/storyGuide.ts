import {type AppState} from './data'
import {persist} from './prefs'
import {brake,lesson as d,type Clip} from './StoryCharts'

export const project='Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động'
export const chapters=['Mục tiêu','Cảm biến','Dữ liệu','Nhận dạng','Dự báo','Kết quả','Kết luận']
export const sequence=[0,1,1,2,3,4,4,5,5,6]
export const nextActions=['Khám phá cảm biến','Xem chuyển động xoay','Xem dữ liệu','Thử nhận dạng','Thử dự báo','Xem số đo thực tế','Xem kết quả dự báo','Xem kết quả nhận dạng','Đến kết luận','Về đầu bài']
export const prompts=[
  'Điện thoại có nhận ra khi xe phanh?',
  'Điện thoại đo chuyển động thế nào?',
  'Dữ liệu cho biết điều gì?',
  'AI nhận ra hành động nào?',
  'Một giây sau, gia tốc X là bao nhiêu?',
  'Mô hình nào dự báo sát nhất?',
  'Có thể dùng để cảnh báo chưa?',
]
export function resetStory(){
  persist('story.step',0)
  persist('story.kind','brake')
  persist('story.tick',brake.tick)
}
export function evidence(state:AppState,step:number,clip:Clip,tick:number){
  const session=d.session
  if(step===0){state.go('overview');return}
  if(step<=3){
    const selected=step===3?clip:brake
    persist('explore.channel',step===2||selected.kind==='turn'?5:0)
    persist('explore.view','Cả hai')
    persist('explore.start.'+session,selected.start-12)
    persist('explore.end.'+session,selected.end+12)
    state.go('explore',session,selected.tick)
    return
  }
  if(step<=6){
    state.setFcKey('LSTM-6:42:10')
    state.go('replay',session,step===4?tick:brake.tick+(step===6?10:0),'RF')
    if(step!==4)persist('replay.pin.'+session,brake.tick)
    return
  }
  if(step===7){
    persist('compare.dimension','Mô hình');persist('compare.driver','Mean');persist('compare.weight','Mean')
    persist('compare.seed',-1);persist('compare.h',10);persist('compare.extra',true)
    state.go('compare')
    return
  }
  if(step===8){
    persist('recognition.driver','All');persist('recognition.unit','Sự kiện')
    state.go('recognition',undefined,undefined,'ET-hold')
    return
  }
  persist('lab.section','Dải dự báo');persist('lab.h',10)
  state.setFcKey('LSTM-6:42:10');state.go('lab',session)
}
