import pandas as pd # 处理excel
import requests # 爬虫基本库，进行与gepia的交互
import re # 正则表达式库，用于爬取数据的处理
import pdfplumber

def get_gene_pdf_url(gene_symbol: str, dataset = 'ESCA'):
    # 通过F12调试得到的点击plot按钮时浏览器发送的请求
    req_url = "http://gepia.cancer-pku.cn/assets/PHP2/survival.php?methodoption=os&" \
    f"dataset={dataset}&signature={gene_symbol}&highcol=%23ff0000&lowcol=%230000ff&groupcutoff1=50" \
    "&groupcutoff2=50&axisunit=month&ifhr=hr&ifconf=conf&signature_norm="

    try:
        req_resp = requests.get(req_url)
        # 检查请求是否成功
        req_resp.raise_for_status()  # 如果状态码不是200，将抛出HTTPError异常
        pdf_name = re.search(r'"outdir":"([^"]+)"', req_resp.text).group(1)
        pdf_url = f"http://gepia.cancer-pku.cn/tmp/{pdf_name}" # 转换为pdf的路径
        return pdf_url

    except requests.exceptions.RequestException as e:
        print(f'Gene {gene_symbol} not found: {e}')
        return 'GENE_NOT_FOUND'

def download_pdf(pdf_url: str, output_path = 'gene.pdf'):
    try:
        pdf_resp = requests.get(pdf_url)
        pdf_resp.raise_for_status() # 检查请求是否成功

        with open(output_path, 'wb') as file: # 将pdf下载下来
            file.write(pdf_resp.content)

    except requests.exceptions.RequestException as e:
        print(f'Pdf download failed: {e}')
        return 'DOWNLOAD_FAILED'
    
def parse_pdf(pdf_path = 'gene.pdf'):
    try:
        with pdfplumber.open("gene.pdf") as pdf: # 进行两个p、HR的提取. r表示原始字符串
            pdf_text = pdf.pages[0].extract_text()

            logrank_p = re.search(r'Logrank p=([\d.]+)', pdf_text) # 注意正则表达式中括号要转义
            if logrank_p: logrank_p = logrank_p.group(1) # 否则保留None

            HR_high = re.search(r'HR\(high\)=([\d.]+)', pdf_text)
            if HR_high: HR_high = HR_high.group(1)
            
            p_HR = re.search(r'p\(HR\)=([\d.]+)', pdf_text)
            if p_HR: p_HR = p_HR.group(1)

            return {
            'logrank_p' : float(logrank_p),
            'HR_high' : float(HR_high),
            'p_HR' : float(p_HR) 
            }
    except Exception as e: # 比如pdf里没有上述参数中的一个, float(None)报错
        print(f'Parse pdf failed: {e}')
        return 'PARSE_FAILED'

# 读取excel
df = pd.read_excel("GSE45670.top.table.xlsx", sheet_name="!!!")
genes = df["Gene.symbol"][0:910] # 提取基因名的列. 这里910行是标红基因的最后一个

res_gene_lst = []
# 进行基因的遍历
for i in genes.values:
    gene_lst = str(i).split("///") # 每行可能有多个基因. 得到每行基因列表
    for gene in gene_lst: # gene是单个基因名
        pdf_url = get_gene_pdf_url(gene)
        if pdf_url == 'GENE_NOT_FOUND':
            continue
        if download_pdf(pdf_url) == 'DOWNLOAD_FAILED':
            continue
        result = parse_pdf()
        if result == 'PARSE_FAILED':
            continue
        # 筛选基因
        if result['logrank_p'] < 0.05 and result['p_HR'] < 0.05 and result['HR_high'] > 1:
            res_gene_lst.append([gene, result['logrank_p'], result['HR_high'], result['p_HR']])
            print(f'{gene} adequate!')
        else:
            print(f'{gene} inadequate.')

# 写入excel
res_df = pd.DataFrame(res_gene_lst, columns=['gene_sym', 'logrank_P', 'HR_high', 'p_HR'])
res_df.to_excel('adequate_genes.xlsx', index=False)
print(f'All done! Number of adequate genes: {len(res_df)}')