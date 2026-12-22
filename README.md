![拼音芫荽 Pinyin Iansui](img/specimen.png)

# 拼音芫荽 Pinyin Iansui

[English below](#english)

在每個繁體中文字上方標好漢語拼音的開源字型。給學中文的孩子、海外的華語老師，和想看懂字怎麼念的人。

這個專案把注音芫荽字旁邊的注音，換成字上方的拼音。

## 原版字型

| 字型 | 作者 | 用在這裡的部分 | 連結 |
|---|---|---|---|
| 芫荽 Iansui | But Ko | 字形 | https://github.com/ButTaiwan/iansui |
| 注音芫荽 Bpmf Iansui | But Ko | 讀音和破音字的順序 | https://github.com/ButTaiwan/bpmfvs |

想要沒有標音的版本，或標注音的版本，請到原作者的專案下載。

## 下載

* 安裝在電腦上：[PinyinIansui-Regular.ttf](fonts/ttf/PinyinIansui-Regular.ttf)
* 放在網頁上：[PinyinIansui-Regular.woff2](fonts/webfonts/PinyinIansui-Regular.woff2)

## 特色

* 橫排、直排都可以用。
* 拼音依台灣讀音，例如「期」標 qí，「危」標 wéi。
* 讀音主要參考教育部資料，非教育部審定。
* 輕聲不標調，例如「的」標 de。
* 拼音用的是芫荽自己的英文字母，和字的筆調一致。

![直排範例](img/vertical.png)

## 破音字

每個字先顯示第一個讀音。要換成別的讀音，在字的後面加一個看不見的選擇字元：U+E01E1 是第二個讀音，U+E01E2 是第三個，依此類推。

選擇的方式和順序與注音芫荽完全相同，所以可以直接用原作者的[讀音選擇工具](https://buttaiwan.github.io/bpmfvs/)選好讀音，再把文字貼過來。

| 輸入 | 顯示 |
|---|---|
| 長 | cháng |
| 長 + U+E01E1 | zhǎng |
| 樂 | lè |
| 樂 + U+E01E1 | yuè |

## 已知限制

* 橫排的行高、直排的字距都比芫荽大，因為要留位置給拼音。
* 直排在 Chrome 測試過。其他軟體若有問題，請回報。
* 「一」和「不」不會自動變調，需要時請自己選讀音。
* 收錄的字和注音芫荽相同，以繁體字為主。

## 自己製作

```
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 scripts/test_font.py
```

程式會下載指定版本的注音芫荽，核對檔案後產生字型。

## 授權

整個專案（字型和製作程式）採用 [SIL Open Font License 1.1](OFL.txt)。

* 可以免費使用，包括商業用途，也可以隨軟體、書或網頁一起發行。
* 可以修改後再公開，但必須用同一種授權，並保留 OFL.txt 裡的版權聲明。
* 不可以單獨販售字型檔。

本專案是獨立的衍生作品，和芫荽、注音芫荽、Klee 的作者沒有合作關係，也未經他們背書。Klee 是 Fontworks 的商標。發現拼音或排版的問題請回報到這裡，不要打擾原作者。

## 致謝

* [Klee One](https://github.com/fontworks-fonts/Klee)，Fontworks
* [芫荽 Iansui](https://github.com/ButTaiwan/iansui)，But Ko
* [注音芫荽 Bpmf Iansui](https://github.com/ButTaiwan/bpmfvs)，But Ko。讀音的整理方式見原作者的[讀音收錄原則](https://github.com/ButTaiwan/bpmfvs/tree/master/phonetic)。

由 [Wonderix](https://wonderix.com) 製作。

---

<a name="english"></a>

# English

An open source Traditional Chinese font with Hanyu Pinyin above every character. Made for children learning Chinese, for teachers outside Taiwan, and for anyone who wants to know how a character is read.

This project takes Bpmf Iansui and replaces the Zhuyin beside each character with Pinyin above it.

## The original fonts

| Font | Author | What comes from it | Link |
|---|---|---|---|
| Iansui 芫荽 | But Ko | The characters | https://github.com/ButTaiwan/iansui |
| Bpmf Iansui 注音芫荽 | But Ko | The readings and their order | https://github.com/ButTaiwan/bpmfvs |

For the font without readings, or with Zhuyin, please go to the author's own projects.

## Download

* To install on a computer: [PinyinIansui-Regular.ttf](fonts/ttf/PinyinIansui-Regular.ttf)
* For web pages: [PinyinIansui-Regular.woff2](fonts/webfonts/PinyinIansui-Regular.woff2)

## What to expect

* It works in horizontal and in vertical text.
* Readings are the ones used in Taiwan, for example 期 qí and 危 wéi.
* The readings mainly follow materials from Taiwan's Ministry of Education. The Ministry has not reviewed or approved this font.
* The neutral tone has no mark, for example 的 de.
* The Pinyin is drawn in Iansui's own Latin letters.

![Vertical text](img/vertical.png)

## Characters with more than one reading

A character shows its first reading. To show another, add an invisible variation selector after it: U+E01E1 for the second reading, U+E01E2 for the third, and so on.

The selectors and their order are the same as in Bpmf Iansui, so you can pick readings with its author's [reading selection tool](https://buttaiwan.github.io/bpmfvs/) and paste the text here.

## Known limits

* Horizontal lines are taller, and characters in vertical text further apart, than Iansui's, to make room for the Pinyin.
* Vertical text has been tested in Chrome. Please report problems in other software.
* 一 and 不 do not change tone by themselves. Pick the reading you need.
* It covers the same characters as Bpmf Iansui, mostly Traditional Chinese.

## Build it yourself

```
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 scripts/test_font.py
```

The script downloads a pinned version of Bpmf Iansui, checks the file, and builds the fonts.

## License

Everything here, fonts and build scripts, is under the [SIL Open Font License 1.1](OFL.txt).

* Use it for free, also commercially, and ship it with software, books or web pages.
* Change it and share your version, under the same license and with the copyright lines in OFL.txt kept.
* Do not sell the font files by themselves.

This is an independent derivative work. It is not affiliated with or endorsed by the authors of Iansui, Bpmf Iansui or Klee. Klee is a trademark of Fontworks. Please report problems with the Pinyin or the layout here, not to them.

Made by [Wonderix](https://wonderix.com).
