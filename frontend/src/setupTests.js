import { HappyDOM } from 'happy-dom'
global.window = new HappyDOM().window
global.document = window.document
global.navigator = window.navigator