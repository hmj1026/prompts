#!/usr/bin/env python3
"""Format all eVoucher API Request/Response sections (3.1–3.7)."""
from __future__ import annotations

import re
from pathlib import Path

from work_dir import get_work_dir

MD = get_work_dir() / "eVoucher_For_POS_v2.7.1_TW.md"

DT = r"`^[2][0][1-9][1-9][0-1][0-9][0-3][0-9][0-2][0-9][0-5][0-9][0-5][0-9]$`"
CH_RE = r"`^[A-Za-z0-9]{1,20}$`"
ACC_RE = r"`^[a-zA-Z0-9/,+]*={0,1}$`（Base64 加密券號）"
CS_RE = r"`^[A-Fa-f0-9]{32}$`"
ENC_RE = r"`\\S{4,20}`"
MC_RE = r"`^\\d{1,50}$`"
PC_RE = r"`^\\d{1,20}$`"
SSN_RE = r"`^[A-Za-z0-9]{1,50}$`"
AMT_RE = r"`^\\d{1,10}$`"
TT_RE = r"`^\\d{3}$`"
MT_RE = r"`^\\d{3}$`"


def endpoint_block(
    service: str,
    prod: str,
    stage: str,
    soap: str,
    *,
    batch: bool = False,
) -> str:
    return f"""**Service：** `{service}`（SOAP）

| 項目 | 值 |
| --- | --- |
| Production URL | `{prod}` |
| Staging URL | `{stage}` |
| SOAPAction | `{soap}` |
| Output Format | `xml` |
"""


def splice_request_response(
    text: str,
    req_marker: str,
    send_marker: str,
    res_marker: str,
    check_marker: str,
    next_marker: str,
    request_body: str,
    response_body: str,
    check_ref: str,
    *,
    pre_request: str = "",
) -> str:
    """Replace flat text between request and check sections."""

    def extract_xml(blob: str, start_tag: str, end_tag: str) -> str:
        i = blob.find(start_tag)
        if i < 0:
            return ""
        j = blob.find(end_tag, i)
        if j < 0:
            return blob[i:]
        return blob[i : j + len(end_tag)]

    i_req = text.index(req_marker)
    i_send = text.index(send_marker)
    i_res = text.index(res_marker)
    i_check = text.index(check_marker)
    if next_marker not in text:
        m = re.search(re.escape(next_marker.split()[0]) + r".*", text[i_check:])
        if not m:
            raise ValueError(f"next_marker not found: {next_marker!r}")
        i_next = i_check + m.start()
    else:
        i_next = text.index(next_marker, i_check)

    old_mid = text[i_send:i_res]
    req_xml = extract_xml(old_mid, "<SOAP-ENV:Envelope", "</SOAP-ENV:Envelope>")
    if not req_xml:
        req_xml = extract_xml(old_mid, "<SOAP-ENV:Envelope", "</SOAP-ENV:Envelope>")

    res_mid = text[i_res:i_check]
    res_xml = extract_xml(res_mid, "<s:Envelope", "</s:Envelope>")

    check_short = f"""{check_marker}

{check_ref}

"""

    new_chunk = (
        pre_request
        + request_body
        + send_marker
        + "\n\n"
        + """| 項目 | 值 |
| --- | --- |
| Method | `POST` |
| Content-Type | `text/xml` |

##### Request Body（Sample Code）

```xml
"""
        + req_xml
        + "\n```\n\n"
        + response_body
        + "\n##### Response Body（Sample Code）\n\n```xml\n"
        + res_xml
        + "\n```\n\n"
        + check_short
    )

    return text[:i_req] + new_chunk + text[i_next:]


def main() -> None:
    text = MD.read_text(encoding="utf-8")

    # --- 3.1 Sign In ---
    req_31 = f"""#### 3.1.2. [Request]

{endpoint_block(
    "ManageTerminal",
    "https://posapi2.ticketxpress.com.tw/POSProxyService.svc",
    "https://stage-posapi2.tixpress.tw/POSProxyService.svc",
    "http://ticketxpress.com.tw/IPOSProxy/ManageTerminal",
)}
> SOAPAction 大小寫須與規格一致。

##### Input Property

| Name | Data Type | Data Format | Required | Comments |
| --- | --- | --- | :---: | --- |
| Channel | string | {CH_RE} | 是 | Staging = `Test`；Production = `POS` |
| Checksum | string | {CS_RE} | 是 | [2.1.3 Manage Terminal Request](#213-manage-terminal-request) |
| ManageTerminalDateTime | string | {DT} | 是 | `yyyyMMddHHmmss` |
| ManageType | string | {MT_RE} | 是 | 固定值 **`101`**（Sign In） |
| MerchantCode | string | {MC_RE} | 是 | 由宜睿提供 |
| ProgramCode | string | {PC_RE} | 是 | 由宜睿提供 |
| ShopCode | string | {MC_RE} | 是 | 由宜睿提供 |
| TerminalSSN | string | {SSN_RE} | 是 | POS 交易序號（當日唯一） |

##### Staging 範例參數

| Name | Value |
| --- | --- |
| ProgramCode | `00001` |
| MerchantCode | `000000000000038` |
| TerminalSSN | `20151015105959000001` |
| ManageTerminalDateTime | `20151015105959` |
| ShopCode | `0000001028` |
| ManageType | `101` |
| Channel | `Test` |
| Checksum | `B43DB40CD926E971464816D781CFF69B` |

##### Checksum（Request）

使用 **SecurityKey**（非 WorkKey）：

```
Channel=MerchantCode=ProgramCode=ShopCode==TerminalSSN=ManageTerminalDateTime=ManageType=SecurityKey
```

範例：

```
Test=000000000000038=00001=0000001028==20151015105959000001=20151015105959=101=BF14C03588F8B095033694D785C87416
```

MD5：`B43DB40CD926E971464816D781CFF69B`

"""

    res_31 = """#### 3.1.4. [Response]

##### Output Property

| Name | Data Type | Comments |
| --- | --- | --- |
| ResponseCode | string | 見 [4.1 Response Code](#41-response-code) |
| Message | string | 見 [4.1 Response Code](#41-response-code) |
| WorkKey | string | 加密 Work Key；供 3.2–3.6 使用（需再以 SecurityKey 解密） |
| ServerDate | string | 簽入日期 `yyyyMMdd` |
| ServerTime | string | 簽入時間 `HHmmss` |
| Checksum | string | [2.1.3](#213-manage-terminal-request) |

##### Checksum（Response 驗證）

```
ResponseCode=WorkKey=SecurityKey=TerminalSSN
```

範例（`WorkKey` 為解密後明文）：`0000=58B7D82CEF6B4084AAA895E2C11ED219=BF14C03588F8B095033694D785C87416=20151015105959000001` → MD5 `483622F256A0ACA624DE266C3CDBD6C1`

##### WorkKey 解密

回傳 `WorkKey` 為密文，以 **SecurityKey** 解密後取得當日 Hex WorkKey（範例：`58B7D82CEF6B4084AAA895E2C11ED219`）。

"""

    text = splice_request_response(
        text,
        "#### 3.1.2. [Request]",
        "#### 3.1.3. [Sending request]",
        "#### 3.1.4. [Response]",
        "#### 3.1.5. [Check Message Validity]",
        "### 3.2. Redeem –",
        req_31,
        res_31,
        "與 [3.1.4 Response](#314-response) 之 **Checksum（Response 驗證）** 相同。",
    )

    # --- 3.4 Batch ---
    params_34 = """#### 3.4.2. [Parameters]

批次查詢以 **`|`** 分隔多筆；僅一筆時結尾仍須 **`|`**。下列欄位可多值（以 `|` 分隔）：`AccountNumber`、`TerminalSSN`、`Checksum`；Response 的 `ResponseCode`、`Message`、`TranCode`、`Balance` 等亦同。

"""

    req_34 = f"""#### 3.4.3. [Request]

{endpoint_block(
    "DoTransaction",
    "https://posapi2.ticketxpress.com.tw/BatchPosProxyService.svc",
    "https://stage-posapi2.tixpress.tw/BatchPosProxyService.svc",
    "http://ticketxpress.com.tw/IBatchPosProxy/DoTransaction",
)}
##### Input Property

| Name | Data Type | Data Format | Required | Comments |
| --- | --- | --- | :---: | --- |
| AccountNumber | string | {ACC_RE} | 是 | 可多筆，以 `\\|` 分隔（加密券號） |
| Channel | string | {CH_RE} | 是 | Staging = `Test`；Production = `POS` |
| Checksum | string | {CS_RE} | 是 | [2.1.2 Do Batch Transaction Request](#212-do-batch-transaction-request)；可多筆 `\\|` 分隔 |
| Encoding | string | {ENC_RE} | 否 | 例：`utf8` |
| MerchantCode | string | {MC_RE} | 是 | 由宜睿提供 |
| ProgramCode | string | {PC_RE} | 是 | 由宜睿提供 |
| ShopCode | string | {MC_RE} | 是 | 由宜睿提供 |
| TerminalSSN | string | {SSN_RE} | 是 | **須為欲查詢交易**之 TerminalSSN；可多筆 `\\|` 分隔 |
| TranTerminalDateTime | string | {DT} | 是 | `yyyyMMddHHmmss` |
| TranType | string | {TT_RE} | 是 | 固定值 **`901`** |

##### Checksum（Request）

```
AccountNumber=Channel=MerchantCode=ProgramCode=ShopCode==TerminalSSN===TranTerminalDateTime=TranType=WorkKey
```

（注意 `TerminalSSN` 後為 **三個 `=`**；AccountNumber 用**明文**券號計算。）

"""

    res_34 = """#### 3.4.5. [Response]

##### Output Property

| Name | Data Type | Comments |
| --- | --- | --- |
| ResponseCode | string | 見 [4.1](#41-response-code)；多筆以 `\\|` 分隔 |
| Message | string | 見 [4.1](#41-response-code)；多筆以 `\\|` 分隔 |
| TranCode | string | 交易授權碼；多筆以 `\\|` 分隔 |
| ServerDate | string | 伺服器日期 |
| ServerTime | string | 伺服器時間 |
| ExpireDateTime | string | 效期；多筆以 `\\|` 分隔 |
| Balance | string | 格式統一用；**查餘額請用 3.5 Verify Account** |
| Checksum | string | [2.1.2](#212-do-batch-transaction-request) |
| ExternalProductCode | string | 商品代碼；多筆以 `\\|` 分隔 |
| ProductName | string | 商品名稱；多筆以 `\\|` 分隔 |

##### Checksum（Response 驗證）

```
ResponseCode=TranCode=ExternalProductCode=ProductName=WorkKey=TerminalSSN
```

（每筆交易分別計算；與 Request 相同之以 `|` 批次回傳。）

"""

    # manual splice for 3.4 - has .2 parameters section
    i_p = text.index("#### 3.4.2. [Parameters]")
    i_next = text.index("### 3.5. Verify Account –")
    i_req = text.index("#### 3.4.3. [Request]", i_p)
    i_send = text.index("#### 3.4.4. [Sending request]")
    i_res = text.index("#### 3.4.5. [Response]")
    i_check = text.index("#### 3.4.6. [Check Message Validity]")

    mid_send = text[i_send:i_res]
    m = re.search(r"(<SOAP-ENV:Envelope.*?</SOAP-ENV:Envelope>)", mid_send, re.S)
    req_xml = m.group(1) if m else ""
    mid_res = text[i_res:i_check]
    m2 = re.search(r"(<s:Envelope.*?</s:Envelope>)", mid_res, re.S)
    res_xml = m2.group(1) if m2 else ""

    block_34 = (
        params_34
        + req_34
        + "#### 3.4.4. [Sending request]\n\n"
        + "| 項目 | 值 |\n| --- | --- |\n"
        + "| Domain（Staging） | `https://stage-posapi2.tixpress.tw/BatchPosProxyService.svc` |\n"
        + "| Method | `POST` |\n"
        + "| SOAPAction | `http://ticketxpress.com.tw/IBatchPosProxy/DoTransaction` |\n"
        + "| Content-Type | `text/xml` |\n\n"
        + "##### Request Body（Sample Code）\n\n```xml\n"
        + req_xml
        + "\n```\n\n"
        + res_34
        + "##### Response Body（Sample Code）\n\n```xml\n"
        + res_xml
        + "\n```\n\n"
        + "#### 3.4.6. [Check Message Validity]\n\n"
        + "與 [3.4.5 Response](#345-response) 之 **Checksum（Response 驗證）** 相同。\n\n"
    )
    text = text[:i_p] + block_34 + text[i_next:]

    # --- 3.5 Verify Account ---
    req_35 = f"""#### 3.5.2. [Request]

{endpoint_block(
    "DoTransaction",
    "https://posapi2.ticketxpress.com.tw/POSProxyService.svc",
    "https://stage-posapi2.tixpress.tw/POSProxyService.svc",
    "http://ticketxpress.com.tw/IPOSProxy/DoTransaction",
)}
##### Input Property

| Name | Data Type | Data Format | Required | Comments |
| --- | --- | --- | :---: | --- |
| AccountNumber | string | {ACC_RE} | 是 | Encrypted voucher number |
| Channel | string | {CH_RE} | 是 | Staging = `Test`；Production = `POS` |
| Checksum | string | {CS_RE} | 是 | [2.1.1](#211-do-transaction-request) |
| Encoding | string | {ENC_RE} | 否 | 例：`utf8` |
| MerchantCode | string | {MC_RE} | 是 | 由宜睿提供 |
| ProgramCode | string | {PC_RE} | 是 | 由宜睿提供 |
| Rsv1 | string | — | 否 | 店號店名，例：`1234567 南港站` |
| Rsv2 | string | — | 否 | 跨日營業歸屬日 XML |
| ShopCode | string | {MC_RE} | 是 | 由宜睿提供 |
| TerminalSSN | string | {SSN_RE} | 是 | POS 交易序號 |
| TranAmount | string | {AMT_RE} | 是 | 固定 **`1`** |
| TranTerminalDateTime | string | {DT} | 是 | `yyyyMMddHHmmss` |
| TranType | string | {TT_RE} | 是 | 固定值 **`104`**（Verify Account） |

##### Checksum（Request）

```
AccountNumber=Channel=MerchantCode=ProgramCode=ShopCode==TerminalSSN=TranAmount==TranTerminalDateTime=TranType=WorkKey
```

"""

    res_35 = """#### 3.5.4. [Response]

##### Output Property

| Name | Data Type | Comments |
| --- | --- | --- |
| ResponseCode | string | 見 [4.1 Response Code](#41-response-code) |
| Message | string | 見 [4.1 Response Code](#41-response-code) |
| TranCode | string | 交易授權碼 |
| ServerDate | string | 伺服器交易日期 |
| ServerTime | string | 伺服器交易時間 |
| ExpireDateTime | string | 序號效期 |
| Balance | string | **餘額型：Balance÷100 為剩餘金額** |
| Checksum | string | [2.1.1](#211-do-transaction-request) |
| ExternalProductCode | string | 商品代碼 |
| ProductName | string | 商品名稱 |

##### Checksum（Response 驗證）

```
ResponseCode=TranCode=ExternalProductCode=ProductName=WorkKey=TerminalSSN
```

"""

    text = splice_request_response(
        text,
        "#### 3.5.2. [Request]",
        "#### 3.5.3. [Sending request]",
        "#### 3.5.4. [Response]",
        "#### 3.5.5. [Check Message Validity]",
        "### 3.6. Test POS –",
        req_35,
        res_35,
        "與 [3.5.4 Response](#354-response) 之 **Checksum（Response 驗證）** 相同。",
    )

    # --- 3.6 Test POS ---
    req_36 = f"""#### 3.6.2. [Request]

{endpoint_block(
    "DoTransaction",
    "https://posapi2.ticketxpress.com.tw/POSProxyService.svc",
    "https://stage-posapi2.tixpress.tw/POSProxyService.svc",
    "http://ticketxpress.com.tw/IPOSProxy/DoTransaction",
)}
##### Input Property

| Name | Data Type | Data Format | Required | Comments |
| --- | --- | --- | :---: | --- |
| AccountNumber | string | {ACC_RE} | 是 | Encrypted voucher number |
| Channel | string | {CH_RE} | 是 | Staging = `Test`；Production = `POS` |
| Checksum | string | {CS_RE} | 是 | [2.1.1](#211-do-transaction-request) |
| Encoding | string | {ENC_RE} | 否 | 例：`utf8` |
| MerchantCode | string | {MC_RE} | 是 | 由宜睿提供 |
| ProgramCode | string | {PC_RE} | 是 | 由宜睿提供 |
| ShopCode | string | {MC_RE} | 是 | 由宜睿提供 |
| TerminalSSN | string | {SSN_RE} | 是 | POS 交易序號 |
| TranAmount | string | {AMT_RE} | 是 | 固定 **`1`** |
| TranTerminalDateTime | string | {DT} | 是 | `yyyyMMddHHmmss` |
| TranType | string | {TT_RE} | 是 | 固定值 **`301`**（Test POS） |

##### Checksum（Request）

```
AccountNumber=Channel=MerchantCode=ProgramCode=ShopCode==TerminalSSN=TranAmount==TranTerminalDateTime=TranType=WorkKey
```

"""

    res_36 = """#### 3.6.4. [Response]

##### Output Property

| Name | Data Type | Comments |
| --- | --- | --- |
| ResponseCode | string | 見 [4.1 Response Code](#41-response-code) |
| Message | string | 見 [4.1 Response Code](#41-response-code) |
| TranCode | string | 交易授權碼 |
| ServerDate | string | 伺服器交易日期 |
| ServerTime | string | 伺服器交易時間 |
| ExpireDateTime | string | 序號效期 |
| Balance | string | 可用餘額／次數 |
| Checksum | string | [2.1.1](#211-do-transaction-request) |
| ExternalProductCode | string | 商品代碼 |
| ProductName | string | 商品名稱 |

##### Checksum（Response 驗證）

```
ResponseCode=TranCode=ExternalProductCode=ProductName=WorkKey=TerminalSSN
```

"""

    text = splice_request_response(
        text,
        "#### 3.6.2. [Request]",
        "#### 3.6.3. [Sending request]",
        "#### 3.6.4. [Response]",
        "#### 3.6.5. [Check Message Validity]",
        "### 3.7. Sign Out –",
        req_36,
        res_36,
        "與 [3.6.4 Response](#364-response) 之 **Checksum（Response 驗證）** 相同。",
    )

    # --- 3.7 Sign Out ---
    req_37 = f"""#### 3.7.2. [Request]

{endpoint_block(
    "ManageTerminal",
    "https://posapi2.ticketxpress.com.tw/POSProxyService.svc",
    "https://stage-posapi2.tixpress.tw/POSProxyService.svc",
    "http://ticketxpress.com.tw/IPOSProxy/ManageTerminal",
)}
##### Input Property

| Name | Data Type | Data Format | Required | Comments |
| --- | --- | --- | :---: | --- |
| Channel | string | {CH_RE} | 是 | Staging = `Test`；Production = `POS` |
| Checksum | string | {CS_RE} | 是 | [2.1.3 Manage Terminal Request](#213-manage-terminal-request) |
| ManageTerminalDateTime | string | {DT} | 是 | `yyyyMMddHHmmss` |
| ManageType | string | {MT_RE} | 是 | 固定值 **`201`**（Sign Out） |
| MerchantCode | string | {MC_RE} | 是 | 由宜睿提供 |
| ProgramCode | string | {PC_RE} | 是 | 由宜睿提供 |
| ShopCode | string | {MC_RE} | 是 | 由宜睿提供 |
| TerminalSSN | string | {SSN_RE} | 是 | POS 交易序號 |

##### Staging 範例參數

| Name | Value |
| --- | --- |
| ProgramCode | `00001` |
| MerchantCode | `000000000000038` |
| TerminalSSN | `20151015105959000063` |
| ManageTerminalDateTime | `20151015105959` |
| ShopCode | `0000001028` |
| ManageType | `201` |
| Channel | `Test` |
| Checksum | `714DA13B6BA384E48759D7672F098182` |

##### Checksum（Request）

```
Channel=MerchantCode=ProgramCode=ShopCode==TerminalSSN=ManageTerminalDateTime=ManageType=SecurityKey
```

"""

    res_37 = """#### 3.7.4. [Response]

##### Output Property

| Name | Data Type | Comments |
| --- | --- | --- |
| ResponseCode | string | 見 [4.1 Response Code](#41-response-code) |
| Message | string | 見 [4.1 Response Code](#41-response-code) |
| WorkKey | string | Sign Out 後通常為空（`nil`） |
| ServerDate | string | 伺服器日期 |
| ServerTime | string | 伺服器時間 |
| Checksum | string | [2.1.3](#213-manage-terminal-request) |

##### Checksum（Response 驗證）

因 Sign out 不需要 WorkKey：

```
ResponseCode==SecurityKey=TerminalSSN
```

"""

    text = splice_request_response(
        text,
        "#### 3.7.2. [Request]",
        "#### 3.7.3. [Sending request]",
        "#### 3.7.4. [Response]",
        "#### 3.7.5. [Check Message Validity]",
        "## 4.",
        req_37,
        res_37,
        "與 [3.7.4 Response](#374-response) 之 **Checksum（Response 驗證）** 相同。",
    )

    # strip leftover margin-only numbers
    text = re.sub(r"\n(?:2[0-7][05]|[0-9]{1,3})\n(?=\n|\[|#|<)", "\n", text)

    # API quick reference table after ## 3. API List
    ref = """
### API 一覽（TranType / Service）

| 章節 | API | Service | TranType / ManageType |
| --- | --- | --- | --- |
| 3.1 | Sign In | ManageTerminal | ManageType **101** |
| 3.2 | Redeem | DoTransaction | **101** |
| 3.3 | Reverse Redemption | DoTransaction | **201** |
| 3.4 | Batch Query Last Txn | BatchPosProxy `DoTransaction` | **901** |
| 3.5 | Verify Account | DoTransaction | **104** |
| 3.6 | Test POS | DoTransaction | **301** |
| 3.7 | Sign Out | ManageTerminal | ManageType **201** |

"""
    if "API 一覽（TranType" not in text:
        text = text.replace(
            "## 3. API List and Description\n",
            "## 3. API List and Description\n" + ref,
            1,
        )

    MD.write_text(text, encoding="utf-8")
    print("formatted all APIs", len(text))


if __name__ == "__main__":
    main()