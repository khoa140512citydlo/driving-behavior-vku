// Compile the same 7-screen component and the compact real clips into one file.
// Nothing in this version fetches the server or relies on an installed font.
import {build} from 'esbuild'
import {readFile,writeFile} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import {resolve} from 'node:path'
const web=fileURLToPath(new URL('.',import.meta.url))
const {outputFiles}=await build({
  absWorkingDir:web,stdin:{contents:
    "import '@fontsource-variable/manrope';import {createRoot} from 'react-dom/client';"+
    "import {StandaloneStory} from './src/Story24';createRoot(document.getElementById('root')).render(<StandaloneStory/>);",
    loader:'tsx',resolveDir:web},
  platform:'browser',target:'es2022',format:'iife',bundle:true,jsx:'automatic',
  define:{'process.env.NODE_ENV':'"production"'},minify:true,write:false,outfile:'out.js',
  loader:{'.svg':'dataurl','.woff2':'dataurl'},legalComments:'inline'
})
const js=outputFiles.find(f=>f.path.endsWith('.js')).text
const css=outputFiles.find(f=>f.path.endsWith('.css')).text
if(/url\((?!['"]?data:)/.test(css)||/<\/script/i.test(js))throw Error('Unexpected remote dependency or unsafe inline script')
const licenses=['react/LICENSE','react-dom/LICENSE','scheduler/LICENSE','lucide-react/LICENSE','@fontsource-variable/manrope/LICENSE']
const notices=(await Promise.all(licenses.map(async s=>s+'\n'+await readFile(resolve(web,'node_modules',s),'utf8'))))
  .join('\n\n').replaceAll('--','—')
const page='<!doctype html><html lang="vi" data-type="software"><head><meta charset="UTF-8">'+
  '<meta name="viewport" content="width=device-width,initial-scale=1">'+
  '<meta name="page-type" content="software"><meta name="site-kind" content="software">'+
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; font-src data:; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; base-uri \'none\'">'+
  '<title>Từ điện thoại đến hành vi lái xe · Driving Behavior V2.4</title><style>body{margin:0}'+css+'</style></head>'+
  '<body><div id="root"></div><script>'+js+'</script><!-- '+notices+' --></body></html>'
await writeFile(resolve(web,'../TRINH_BAY_V24.html'),page,'utf8')
console.log('TRINH_BAY_V24.html',Buffer.byteLength(page),'bytes')
