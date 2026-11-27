"""Measure actual composited glass backgrounds, including gradients and wallpaper.

Hide only the target text, capture its text bounds, and sample the rendered pixels
with Chrome's native PNG decoder. No opaque-background assumption or image library.
"""
import json


def check(client, selectors, minimum=4.5):
    scroll=client.js('[scrollX,scrollY]')
    results=[]
    try:
        for selector in selectors:
            geometry=client.js('''(()=>{const n=document.querySelector('''+json.dumps(selector)+''');
              n.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
              const walker=document.createTreeWalker(n,NodeFilter.SHOW_TEXT),rects=[];
              while(walker.nextNode())if(walker.currentNode.textContent.trim()){
                const r=document.createRange();r.selectNodeContents(walker.currentNode);rects.push(...r.getClientRects());}
              const box=rects.length?{left:Math.min(...rects.map(r=>r.left)),right:Math.max(...rects.map(r=>r.right)),top:Math.min(...rects.map(r=>r.top)),bottom:Math.max(...rects.map(r=>r.bottom))}:n.getBoundingClientRect(),left=Math.max(0,Math.ceil(box.left)),top=Math.max(0,Math.ceil(box.top));
              const width=Math.min(document.documentElement.clientWidth,Math.floor(box.right))-left,height=Math.min(innerHeight,Math.floor(box.bottom))-top;
              const color=getComputedStyle(n).color;n.dataset.contrastSample='true';
              const style=document.createElement('style');style.id='contrastSampleStyle';
              style.textContent='[data-contrast-sample],[data-contrast-sample] *{color:transparent!important;text-shadow:none!important}';document.head.append(style);
              return {color,x:left,y:top,width,height};})()''')
            try:
                assert geometry['width']>0 and geometry['height']>0, (selector,geometry)
                color=geometry.pop('color')
                # Capture the full visible composition and crop after decoding,
                # so the test samples the same backdrop layers the user sees.
                png=client.call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})['data']
                expression='''(async()=>{const image=new Image();image.src='''+json.dumps('data:image/png;base64,'+png)+''';await image.decode();
                  const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;const c=canvas.getContext('2d');
                  c.drawImage(image,0,0);const pixels=c.getImageData('''+str(geometry['x'])+','+str(geometry['y'])+','+str(geometry['width'])+','+str(geometry['height'])+''').data;
                  c.clearRect(0,0,1,1);c.fillStyle='''+json.dumps(color)+''';c.fillRect(0,0,1,1);const foreground=c.getImageData(0,0,1,1).data;
                  const luminance=(r,g,b)=>[r,g,b].reduce((sum,v,i)=>{v/=255;return sum+(v<=.04045?v/12.92:((v+.055)/1.055)**2.4)*[.2126,.7152,.0722][i]},0);
                  const fg=luminance(...foreground);let ratio=Infinity,worst;
                  for(let i=0;i<pixels.length;i+=4){const bg=luminance(pixels[i],pixels[i+1],pixels[i+2]);const candidate=(Math.max(fg,bg)+.05)/(Math.min(fg,bg)+.05);
                    if(candidate<ratio){ratio=candidate;worst=[...pixels.slice(i,i+3)];}}
                  return {ratio,foreground:[...foreground],background:worst,pixels:pixels.length/4};})()'''
                response=client.call('Runtime.evaluate',{'expression':expression,'returnByValue':True,'awaitPromise':True})
                assert 'exceptionDetails' not in response, response
                result=response['result']['value'];results.append(result)
                if result['ratio']<minimum:
                    import base64
                    from pathlib import Path
                    destination=Path(__file__).resolve().parents[1]/'.test-artifacts'/'midnight-glass'
                    destination.mkdir(parents=True,exist_ok=True)
                    (destination/'contrast-failure.png').write_bytes(base64.b64decode(png))
                    (destination/'contrast-failure.json').write_text(json.dumps({'selector':selector,'geometry':geometry,'sample':result},indent=2))
                assert result['ratio']>=minimum, (selector,result)
            finally:
                client.js('document.getElementById("contrastSampleStyle")?.remove();document.querySelectorAll("[data-contrast-sample]").forEach(n=>delete n.dataset.contrastSample)')
    finally:
        client.js(f'window.scrollTo({scroll[0]},{scroll[1]})')
    return results
