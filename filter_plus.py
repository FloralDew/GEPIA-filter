# 本程序在原有基础上引入异步http请求，提高效率. 但这种方法的难点在于判断所有请求都已完成

import pandas as pd # 处理excel
from requests_futures.sessions import FuturesSession # 用于异步http请求
import re # 正则表达式库，用于爬取数据的处理
import pdfplumber
import io
import time

adequate_gene_lst = []

# 读取excel
df = pd.read_excel("GSE45670.top.table.xlsx", sheet_name="!!!")
genes = df["Gene.symbol"][0:910] # 提取基因名的列. 这里910行是标红基因的最后一个

def parse_pdf_callback(pdf_future): # parse pdf的回调函数, 在此parse pdf
    try:
        res = pdf_future.result()
        res.raise_for_status()
        pdf_data = io.BytesIO(res.content)
        pdf_file = pdfplumber.open(pdf_data) # 这样就不用将pdf下载到本地了
        pdf_text = pdf_file.pages[0].extract_text()

        gene_symbol = re.search(r'Low (\S+) TPM', pdf_text).group(1) # 基因名称
        logrank_p = re.search(r'Logrank p=([\d.]+)', pdf_text) # 注意正则表达式中括号要转义
        logrank_p = float(logrank_p.group(1)) if logrank_p else -1 # 处理None
        HR_high = re.search(r'HR\(high\)=([\d.]+)', pdf_text)
        HR_high = float(HR_high.group(1)) if HR_high else -1
        p_HR = re.search(r'p\(HR\)=([\d.]+)', pdf_text)
        p_HR = float(p_HR.group(1)) if p_HR else -1

        # 筛选基因
        if logrank_p < 0.05 and p_HR < 0.05 and HR_high > 1:
            adequate_gene_lst.append([gene_symbol, logrank_p, HR_high, p_HR])
            print(f'{gene_symbol} adequate!')
        else:
            print(f'{gene_symbol} inadequate.')

    except Exception as e:
        print(e)

session_download = FuturesSession()
def get_gene_pdf_names_callback(name_future): # 第一次请求成功的回调函数, 在此下载pdf
    try:
        res = name_future.result() # 阻塞直到得到结果
        res.raise_for_status()
        pdf_name = re.search(r'"outdir":"([^"]+)"', res.text).group(1) # 一般都有，不会出错
        pdf_url = f"http://gepia.cancer-pku.cn/tmp/{pdf_name}" # 转换为pdf的路径
        pdf_future = session_download.get(pdf_url)
        pdf_future.add_done_callback(parse_pdf_callback)

    except Exception as e:
        print(e)

# 一次性提交所有获取pdf名称的http请求
session_get_name = FuturesSession() # 默认最多八线并进
def get_gene_pdf_names(dataset = 'ESCA'):
    total_requests = 0
    for i in genes.values:
        gene_lst = str(i).split("///") # 每行可能有多个基因. 得到每行基因列表
        for gene in gene_lst: # gene是单个基因名
            total_requests += 1
            req_url = "http://gepia.cancer-pku.cn/assets/PHP2/survival.php?methodoption=os&" \
            f"dataset={dataset}&signature={gene}&highcol=%23ff0000&lowcol=%230000ff&groupcutoff1=50" \
            "&groupcutoff2=50&axisunit=month&ifhr=hr&ifconf=conf&signature_norm="
            name_future = session_get_name.get(req_url)
            name_future.add_done_callback(get_gene_pdf_names_callback)

    print(f"Number of total requests: {total_requests}. All requested...")

if __name__ == '__main__':
    start_time = time.time()
    get_gene_pdf_names()
    # 阻塞直到所有任务(包括回调)完成，否则主线程退出了就会提示cannot schedule new futures after interpreter shutdown
    session_get_name.executor.shutdown(wait=True)
    session_download.executor.shutdown(wait=True)

    if adequate_gene_lst:
        result_df = pd.DataFrame(adequate_gene_lst, 
                                columns=['Gene', 'Logrank_p', 'HR_high', 'p_HR'])
        result_df.to_excel("adequate_genes.xlsx", index=False)
        print(f"✅ Found {len(adequate_gene_lst)} adequate genes. Saved to adequate_genes.xlsx.")
    else:
        print('No adequate gene found.')

    end_time = time.time()
    print('time: {0:.2f}'.format(end_time - start_time))