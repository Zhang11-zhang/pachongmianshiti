import requests
from bs4 import BeautifulSoup
import concurrent.futures
import time
import re


def get_baidu_search_results(page_num):
    """
    获取百度搜索结果页面
    page_num: 页码，每页10个结果，第一页为0，第二页为10，以此类推
    """
    cookies = {
        'BAIDUID_BFESS': '095728EC0F78CED25CAACDB5877003A7:FG=1',
    }

    headers = {
        'Accept': '*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Cache-Control': 'no-cache',
        'Connection': 'keep-alive',
        'Pragma': 'no-cache',
        'Referer': f'https://www.baidu.com/s?wd=%E4%BA%BA%E5%B7%A5%E6%99%BA%E8%83%BD%20filetype%3Apdf&pn={page_num}',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-origin',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36',
        'X-Requested-With': 'XMLHttpRequest',
        'is_referer': 'https://www.baidu.com/s?ie=utf-8&f=8&rsv_bp=1&tn=baidu&wd=%E4%BA%BA%E5%B7%A5%E6%99%BA%E8%83%BD%20filetype%3Apdf',
        'is_xhr': '1',
        'sec-ch-ua': '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
    }

    params = [
        ('ie', 'utf-8'),
        ('mod', '1'),
        ('isbd', '1'),
        ('isid', '095728003A742234'),
        ('wd', '人工智能 filetype:pdf'),
        ('pn', str(page_num)),  # 动态设置页码
        ('oq', '人工智能 filetype:pdf'),
        ('ie', 'utf-8'),
        ('usm', '5'),
        ('rsv_pq', 'b0ed5cd3000fc3da'),
        ('rsv_t', 'eee7NMZjTlQmjOimzUVeKGTufnGEP/8i4Gv1a8o9W9ELx4bLIVDnDs6j2as'),
        ('bs', '人工智能 filetype:pdf'),
        ('rsv_sid', 'undefined'),
        ('_ss', '1'),
        ('clist', ''),
        ('hsug', ''),
        ('f4s', '1'),
        ('csor', '0'),
        ('_cr1', '28400'),
    ]

    try:
        response = requests.get(
            'https://www.baidu.com/s',
            params=params,
            cookies=cookies,
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            return page_num, response.text
        else:
            print(f"页面 {page_num} 请求失败，状态码: {response.status_code}")
            return page_num, None
    except Exception as e:
        print(f"页面 {page_num} 请求异常: {e}")
        return page_num, None


def parse_search_results(html):
    """
    从HTML中解析搜索结果URL（百度搜索结果链接）
    """
    urls = []
    if not html:
        return urls
    soup = BeautifulSoup(html, 'html.parser')
    # 查找所有搜索结果标题的链接
    result_blocks = soup.find_all('h3')

    for block in result_blocks:
        link = block.find('a')
        if link and link.get('href'):
            # 获取百度搜索结果链接（包含重定向的链接）
            baidu_url = link['href']
            if baidu_url.startswith('http'):
                urls.append(baidu_url)

    # 备选方案：查找所有包含结果的容器
    result_containers = soup.find_all('div', class_=re.compile(r'result'))
    for container in result_containers:
        link = container.find('a')
        if link and link.get('href'):
            baidu_url = link['href']
            if baidu_url.startswith('http'):
                urls.append(baidu_url)

    return urls


def save_urls_to_file(all_urls, filename='google_search_results.txt'):
    """
    将URL按页码顺序保存到文件
    """
    with open(filename, 'w', encoding='utf-8') as f:
        total_count = 0
        for page_num, urls in enumerate(all_urls):
            f.write(f"=== 第 {page_num + 1} 页 ===\n")
            for i, url in enumerate(urls, 1):
                f.write(f"{i}. {url}\n")
                total_count += 1
    print(f"已保存 {total_count} 个搜索结果URL到 {filename}")


def main():
    """
    主函数：顺序获取前5页搜索结果
    """
    max_pages = 5  # 只获取前5页
    results_per_page = 10

    print("开始获取百度搜索结果（前5页）...")

    all_page_urls = []  # 按页码顺序存储结

    #多线程
    all_page_urls = [None] * max_pages  # 预分配列表
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        future_to_index = {
            executor.submit(get_baidu_search_results, page * results_per_page): page
            for page in range(max_pages)
        }

        for future in concurrent.futures.as_completed(future_to_index):
            page_index = future_to_index[future]
            try:
                page_num, html = future.result()
                if html:
                    urls = parse_search_results(html)
                    all_page_urls[page_index] = urls
                    print(f"第 {page_index + 1} 页获取到 {len(urls)} 个搜索结果")
                else:
                    all_page_urls[page_index] = []
                    print(f"第 {page_index + 1} 页获取失败")
            except Exception as e:
                print(f"第 {page_index + 1} 页处理异常: {e}")
                all_page_urls[page_index] = []

            time.sleep(1)

    # 显示统计信息
    print(f"\n=== 统计信息 ===")
    total_urls = 0
    for i, urls in enumerate(all_page_urls, 1):
        print(f"第 {i} 页: {len(urls)} 个结果")
        total_urls += len(urls)
    print(f"总计: {total_urls} 个搜索结果")

    # 保存到文件
    save_urls_to_file(all_page_urls)


if __name__ == "__main__":
    results = main()