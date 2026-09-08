import { createApp } from 'vue'
import { createPinia } from 'pinia'
import './style.css'

// Vant 组件（按需引入常用组件）
import {
  Button,
  Cell,
  CellGroup,
  Field,
  Form,
  Icon,
  Image as VanImage,
  Lazyload,
  List,
  Loading,
  NavBar,
  Notify,
  Popup,
  Sidebar,
  SidebarItem,
  Switch,
  Tag,
  TextEllipsis,
  Toast,
  Uploader,
} from 'vant'

import 'vant/lib/index.css'

import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(Lazyload)

// 注册常用组件
const components = [
  Button,
  Cell,
  CellGroup,
  Field,
  Form,
  Icon,
  VanImage,
  List,
  Loading,
  NavBar,
  Popup,
  Sidebar,
  SidebarItem,
  Switch,
  Tag,
  TextEllipsis,
  Uploader,
]
components.forEach((c) => app.use(c))

app.mount('#app')

// 导出供组件调用
export { Toast, Notify }
