$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$outputPath = Join-Path $root "Final_Project_Presentation.pptx"
$figuresDir = Join-Path $root "figures"

function Resolve-FigurePath {
    param(
        [Parameter(Mandatory = $true)]
        [string]$figuresDir,
        [Parameter(Mandatory = $true)]
        [string[]]$preferredFiles,
        [string[]]$fallbackFilters = @()
    )

    foreach ($file in $preferredFiles) {
        $candidate = Join-Path $figuresDir $file
        if (Test-Path -LiteralPath $candidate) {
            return $candidate
        }
    }

    foreach ($filter in $fallbackFilters) {
        $match = Get-ChildItem -LiteralPath $figuresDir -Filter $filter -File -ErrorAction SilentlyContinue |
            Sort-Object Name |
            Select-Object -First 1
        if ($match) {
            return $match.FullName
        }
    }

    return (Join-Path $figuresDir $preferredFiles[0])
}

$archImage = Join-Path $figuresDir "1.png"
$dashboardImage = Resolve-FigurePath -figuresDir $figuresDir -preferredFiles @("dashboard_homeassistant.png") -fallbackFilters @("HomeAssistant*.png", "dashboard*.png")
$tasmotaImage = Resolve-FigurePath -figuresDir $figuresDir -preferredFiles @("tasmota_panel.png") -fallbackFilters @("Tasmota*.png", "tasmota*.png")

function Set-TextStyle {
    param(
        $range,
        [string]$fontName = "Calibri",
        [int]$fontSize = 20,
        [bool]$bold = $false,
        [int]$rgb = 0x222222
    )

    $range.Font.Name = $fontName
    $range.Font.Size = $fontSize
    $range.Font.Bold = [int]$bold
    $range.Font.Color.RGB = $rgb
}

function Add-Textbox {
    param(
        $slide,
        [string]$text,
        [float]$left,
        [float]$top,
        [float]$width,
        [float]$height,
        [int]$fontSize = 20,
        [bool]$bold = $false,
        [int]$rgb = 0x222222,
        [string]$fontName = "Calibri"
    )

    $shape = $slide.Shapes.AddTextbox(1, $left, $top, $width, $height)
    $shape.TextFrame.TextRange.Text = $text
    $shape.TextFrame.WordWrap = -1
    $shape.TextFrame.MarginLeft = 6
    $shape.TextFrame.MarginRight = 6
    $shape.TextFrame.MarginTop = 4
    $shape.TextFrame.MarginBottom = 4
    Set-TextStyle -range $shape.TextFrame.TextRange -fontName $fontName -fontSize $fontSize -bold $bold -rgb $rgb
    return $shape
}

function Add-Title {
    param(
        $slide,
        [string]$text
    )

    $title = Add-Textbox -slide $slide -text $text -left 40 -top 24 -width 860 -height 40 -fontSize 26 -bold $true -rgb 0x143B5D
    return $title
}

function Add-Accent {
    param($slide)

    $bar = $slide.Shapes.AddShape(1, 24, 20, 8, 500)
    $bar.Fill.ForeColor.RGB = 0x2D8C7F
    $bar.Line.Visible = 0
}

function Add-Panel {
    param(
        $slide,
        [float]$left,
        [float]$top,
        [float]$width,
        [float]$height,
        [int]$fillRgb = 0xF3F6F8
    )

    $shape = $slide.Shapes.AddShape(1, $left, $top, $width, $height)
    $shape.Fill.ForeColor.RGB = $fillRgb
    $shape.Line.ForeColor.RGB = 0xD8E0E6
    $shape.Line.Weight = 1
    return $shape
}

function Add-PictureSafe {
    param(
        $slide,
        [string]$path,
        [float]$left,
        [float]$top,
        [float]$width,
        [float]$height
    )

    if (Test-Path -LiteralPath $path) {
        $pic = $slide.Shapes.AddPicture($path, $false, $true, $left, $top, $width, $height)
        return $pic
    }
    return $null
}

$ppt = $null
$presentation = $null

try {
    $ppt = New-Object -ComObject PowerPoint.Application
    $ppt.Visible = -1
    $presentation = $ppt.Presentations.Add()
    $presentation.PageSetup.SlideWidth = 960
    $presentation.PageSetup.SlideHeight = 540

    $slide = $presentation.Slides.Add(1, 12)
    Add-Accent $slide
    $banner = $slide.Shapes.AddShape(1, 40, 92, 70, 10)
    $banner.Fill.ForeColor.RGB = 0x2D8C7F
    $banner.Line.Visible = 0
    Add-Textbox -slide $slide -text "Building a Local MQTT Hub with Home Assistant Integration" -left 40 -top 115 -width 840 -height 110 -fontSize 28 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "Supervisor Presentation" -left 42 -top 230 -width 300 -height 28 -fontSize 18 -bold $true -rgb 0x2D8C7F | Out-Null
    Add-Textbox -slide $slide -text "Yue Tan`r`nTelecommunications Engineering and Management`r`nApril 2026" -left 42 -top 285 -width 360 -height 90 -fontSize 18 -rgb 0x333333 | Out-Null
    Add-Textbox -slide $slide -text "A local-first smart home platform combining Raspberry Pi, MQTT, Zigbee, and Home Assistant for private and resilient automation." -left 42 -top 400 -width 820 -height 55 -fontSize 18 -rgb 0x444444 | Out-Null

    $slide = $presentation.Slides.Add(2, 12)
    Add-Accent $slide
    Add-Title $slide "1. Motivation and Project Aims" | Out-Null
    Add-Panel -slide $slide -left 50 -top 92 -width 390 -height 370 | Out-Null
    Add-Panel -slide $slide -left 470 -top 92 -width 420 -height 370 | Out-Null
    Add-Textbox -slide $slide -text "Why this project" -left 68 -top 112 -width 220 -height 30 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "- Many smart home platforms depend on cloud services.`r`n- This can create higher latency and weaker resilience during Internet outages.`r`n- External data processing also raises privacy and vendor lock-in concerns.`r`n- A local-first design keeps control logic and data inside the home network." -left 68 -top 156 -width 340 -height 260 -fontSize 19 -rgb 0x333333 | Out-Null
    Add-Textbox -slide $slide -text "Main aims" -left 490 -top 112 -width 220 -height 30 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "- Build a low-cost local smart home hub on Raspberry Pi.`r`n- Integrate both MQTT over Wi-Fi and Zigbee in one platform.`r`n- Enable real-time monitoring, visualization, and local automation.`r`n- Improve privacy, extensibility, and WAN-independent operation." -left 490 -top 156 -width 360 -height 260 -fontSize 19 -rgb 0x333333 | Out-Null

    $slide = $presentation.Slides.Add(3, 12)
    Add-Accent $slide
    Add-Title $slide "2. Overall System Architecture" | Out-Null
    Add-Textbox -slide $slide -text "Core architecture" -left 52 -top 92 -width 220 -height 28 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "- Raspberry Pi hosts Mosquitto, Home Assistant, and the Zigbee coordinator.`r`n- ESP8266 with Tasmota publishes DHT11 sensor data through MQTT.`r`n- ESP32-C6 acts as a Zigbee end device for low-power sensing.`r`n- Home Assistant unifies both paths into one dashboard and automation layer." -left 52 -top 128 -width 325 -height 280 -fontSize 18 -rgb 0x333333 | Out-Null
    Add-Textbox -slide $slide -text "Demo setup: 1 MQTT node (ESP8266) + 1 Zigbee node (ESP32-C6).`r`nCompatible with many other MQTT/Zigbee smart-home devices." -left 52 -top 410 -width 325 -height 60 -fontSize 15 -rgb 0x555555 | Out-Null
    Add-PictureSafe -slide $slide -path $archImage -left 390 -top 100 -width 510 -height 360 | Out-Null
    Add-Textbox -slide $slide -text "Two communication paths, one local control platform." -left 392 -top 468 -width 500 -height 24 -fontSize 16 -rgb 0x666666 | Out-Null

    $slide = $presentation.Slides.Add(4, 12)
    Add-Accent $slide
    Add-Title $slide "3. Progress and Implementation So Far" | Out-Null
    Add-Panel -slide $slide -left 48 -top 95 -width 535 -height 365 | Out-Null
    Add-Textbox -slide $slide -text "Completed implementation milestones" -left 66 -top 114 -width 360 -height 28 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "1. Deployed Raspberry Pi hub with Mosquitto and Home Assistant.`r`n2. Configured broker authentication, retained messages, and LWT.`r`n3. Integrated ESP8266 + DHT11 + OLED through MQTT using Tasmota.`r`n4. Added Zigbee USB coordinator and ESP32-C6 Zigbee end device.`r`n5. Mapped both MQTT and Zigbee data into Home Assistant entities.`r`n6. Built dashboard views and threshold-based local automation." -left 66 -top 152 -width 485 -height 280 -fontSize 18 -rgb 0x333333 | Out-Null
    Add-PictureSafe -slide $slide -path $tasmotaImage -left 610 -top 118 -width 250 -height 188 | Out-Null
    Add-Textbox -slide $slide -text "Tasmota simplified Wi-Fi device setup, MQTT configuration, and GPIO mapping." -left 610 -top 324 -width 250 -height 90 -fontSize 16 -rgb 0x555555 | Out-Null

    $slide = $presentation.Slides.Add(5, 12)
    Add-Accent $slide
    Add-Title $slide "4. Demonstration of the Integrated Platform" | Out-Null
    Add-PictureSafe -slide $slide -path $dashboardImage -left 48 -top 102 -width 470 -height 305 | Out-Null
    Add-Panel -slide $slide -left 540 -top 102 -width 345 -height 305 | Out-Null
    Add-Textbox -slide $slide -text "What the dashboard shows" -left 560 -top 122 -width 240 -height 28 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "- MQTT and Zigbee data appear together in one interface.`r`n- Sensor values are exposed as Home Assistant entities.`r`n- The dashboard supports local monitoring and state visibility.`r`n- This confirms end-to-end integration from sensing to application layer." -left 560 -top 165 -width 290 -height 210 -fontSize 18 -rgb 0x333333 | Out-Null
    Add-Textbox -slide $slide -text "Result: the project works as a usable local smart home platform, not just as isolated hardware tests." -left 48 -top 430 -width 835 -height 36 -fontSize 18 -bold $true -rgb 0x2D8C7F | Out-Null

    $slide = $presentation.Slides.Add(6, 12)
    Add-Accent $slide
    Add-Title $slide "5. Main Findings and Results" | Out-Null
    Add-Panel -slide $slide -left 50 -top 96 -width 390 -height 360 | Out-Null
    Add-Panel -slide $slide -left 470 -top 96 -width 420 -height 360 | Out-Null
    Add-Textbox -slide $slide -text "Verified results" -left 68 -top 116 -width 220 -height 28 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "- Stable MQTT telemetry from the ESP8266 Wi-Fi node.`r`n- Successful Zigbee join and data delivery from the ESP32-C6.`r`n- Correct entity creation in Home Assistant for both protocols.`r`n- Local automation loop from sensor update to control action." -left 68 -top 160 -width 340 -height 240 -fontSize 18 -rgb 0x333333 | Out-Null
    Add-Textbox -slide $slide -text "Why these results matter" -left 490 -top 116 -width 250 -height 28 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "- The platform remained functional inside the LAN without cloud dependence.`r`n- Dual-protocol integration made the hub more realistic and extensible.`r`n- Home Assistant hid protocol differences behind one entity model.`r`n- The project demonstrates a feasible privacy-oriented alternative to cloud-centric smart homes." -left 490 -top 160 -width 360 -height 250 -fontSize 18 -rgb 0x333333 | Out-Null

    $slide = $presentation.Slides.Add(7, 12)
    Add-Accent $slide
    Add-Title $slide "6. Challenges and Current Limitations" | Out-Null
    Add-Panel -slide $slide -left 50 -top 96 -width 392 -height 356 | Out-Null
    Add-Panel -slide $slide -left 470 -top 96 -width 420 -height 356 | Out-Null
    Add-Textbox -slide $slide -text "Observed challenges" -left 68 -top 116 -width 230 -height 28 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "- Device reconnection delay after reboot or power cycling.`r`n- Temporary stale-state or silent-node behaviour during recovery.`r`n- Current evaluation is mainly functional rather than deeply quantitative.`r`n- The prototype scale is still limited to a small number of devices." -left 68 -top 160 -width 344 -height 240 -fontSize 18 -rgb 0x333333 | Out-Null
    Add-Textbox -slide $slide -text "Mitigation already introduced" -left 490 -top 116 -width 280 -height 28 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "- Static IP assignment to reduce reconnection overhead.`r`n- Retained messages for faster state recovery.`r`n- Last Will and Testament for better availability awareness.`r`n- Conservative automation logic to reduce the impact of transient inconsistency." -left 490 -top 160 -width 360 -height 230 -fontSize 18 -rgb 0x333333 | Out-Null

    $slide = $presentation.Slides.Add(8, 12)
    Add-Accent $slide
    Add-Title $slide "7. Plan for Completing the Remaining Work" | Out-Null
    Add-Panel -slide $slide -left 52 -top 100 -width 830 -height 338 | Out-Null
    Add-Textbox -slide $slide -text "Next steps" -left 72 -top 120 -width 180 -height 28 -fontSize 20 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "1. Add more quantitative evaluation, including latency, reconnection time, and automation consistency.`r`n2. Extend the deployment to more devices and more rooms to test scalability.`r`n3. Strengthen security with tighter access policies and more formal device provisioning.`r`n4. Improve reliability through better fault recovery and state synchronization.`r`n5. Develop richer automation rules with multi-condition and context-aware logic." -left 72 -top 164 -width 770 -height 220 -fontSize 19 -rgb 0x333333 | Out-Null
    Add-Textbox -slide $slide -text "The remaining work focuses on strengthening evidence, robustness, and scalability rather than rebuilding the core system." -left 72 -top 392 -width 760 -height 30 -fontSize 18 -bold $true -rgb 0x2D8C7F | Out-Null

    $slide = $presentation.Slides.Add(9, 12)
    Add-Accent $slide
    Add-Title $slide "8. Conclusion" | Out-Null
    Add-Textbox -slide $slide -text "This project delivered a local-first smart home hub that integrates Raspberry Pi, Mosquitto, Home Assistant, MQTT over Wi-Fi, and Zigbee into one practical platform." -left 58 -top 135 -width 800 -height 70 -fontSize 22 -bold $true -rgb 0x143B5D | Out-Null
    Add-Textbox -slide $slide -text "- Achieved local sensing, local message routing, dashboard visualization, and local automation.`r`n- Demonstrated that multi-protocol integration is feasible with low-cost open-source components.`r`n- Highlighted reliability and recovery as the most important next refinement areas." -left 58 -top 245 -width 780 -height 130 -fontSize 20 -rgb 0x333333 | Out-Null
    Add-Textbox -slide $slide -text "Thank you. Questions?" -left 58 -top 418 -width 360 -height 32 -fontSize 24 -bold $true -rgb 0x2D8C7F | Out-Null

    if (Test-Path -LiteralPath $outputPath) {
        Remove-Item -LiteralPath $outputPath -Force
    }

    $presentation.SaveAs($outputPath)
    $presentation.Close()
    $ppt.Quit()

    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($presentation) | Out-Null
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($ppt) | Out-Null

    Write-Output "Created: $outputPath"
}
catch {
    if ($presentation -ne $null) {
        try { $presentation.Close() } catch {}
    }
    if ($ppt -ne $null) {
        try { $ppt.Quit() } catch {}
    }
    throw
}
