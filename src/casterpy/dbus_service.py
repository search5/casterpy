"""
casterpy D-Bus 서비스.

Api 클래스의 모든 기능을 D-Bus 인터페이스로 노출한다.
복잡한 반환값(dict, list)은 JSON 문자열로 직렬화하여 전달한다.

외부에서 busctl, dbus-send, pydbus 등으로 casterpy를 제어할 수 있다.

버스 이름: kr.andrew.daggun.casterpy
오브젝트 경로: /kr/andrew/daggun/casterpy
"""

import json
import threading
import sys

try:
    from pydbus.generic import signal as _dbus_signal
except ImportError:
    _dbus_signal = None

DBUS_NAME = "kr.andrew.daggun.casterpy"
DBUS_PATH = "/kr/andrew/daggun/casterpy"


class CasterpyDBusService:
    """
    <node>
        <interface name="kr.andrew.daggun.casterpy">
            <annotation name="org.freedesktop.DBus.Description"
                value="casterpy 팟캐스트 플레이어 — 구독, 에피소드, 재생, 다운로드, 설정을 제어하는 D-Bus 인터페이스"/>

            <!-- ==================== 구독 관리 ==================== -->

            <method name="GetSubscriptions">
                <annotation name="org.freedesktop.DBus.Description"
                    value="구독 중인 모든 팟캐스트 목록을 JSON 배열로 반환한다. 각 항목에는 id, title, description, feed_url, artwork_url, last_updated가 포함된다."/>
                <arg type="s" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="팟캐스트 목록 JSON 배열. 예: [{&quot;id&quot;:1, &quot;title&quot;:&quot;...&quot;, ...}]"/>
                </arg>
            </method>

            <method name="Subscribe">
                <annotation name="org.freedesktop.DBus.Description"
                    value="RSS 피드 URL로 새 팟캐스트를 구독한다. 피드를 파싱하여 팟캐스트와 에피소드를 DB에 저장한 뒤, 생성된 팟캐스트 정보를 반환한다."/>
                <arg type="s" name="url" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="RSS 피드 URL (예: https://example.com/feed.xml)"/>
                </arg>
                <arg type="s" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="생성된 팟캐스트 정보 JSON 객체"/>
                </arg>
            </method>

            <method name="Unsubscribe">
                <annotation name="org.freedesktop.DBus.Description"
                    value="팟캐스트 구독을 해제한다. 해당 팟캐스트와 모든 에피소드, 설정이 DB에서 삭제된다."/>
                <arg type="i" name="podcast_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="삭제할 팟캐스트 ID"/>
                </arg>
            </method>

            <!-- ==================== 에피소드 ==================== -->

            <method name="GetEpisodes">
                <annotation name="org.freedesktop.DBus.Description"
                    value="특정 팟캐스트의 에피소드 목록을 최신순으로 반환한다."/>
                <arg type="i" name="podcast_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="팟캐스트 ID"/>
                </arg>
                <arg type="s" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="에피소드 목록 JSON 배열. 각 항목에는 id, title, description, audio_url, duration, published_at, local_path, last_position, played가 포함된다."/>
                </arg>
            </method>

            <method name="GetAppState">
                <annotation name="org.freedesktop.DBus.Description"
                    value="앱 전체 상태를 반환한다. subscriptions(구독 목록)와 episodes(전체 에피소드 + 팟캐스트 정보)를 포함한다. 앱 초기화 시 1회 호출용."/>
                <arg type="s" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="앱 상태 JSON 객체. {&quot;subscriptions&quot;: [...], &quot;episodes&quot;: [...]}"/>
                </arg>
            </method>

            <method name="GetPodcastDetail">
                <annotation name="org.freedesktop.DBus.Description"
                    value="특정 팟캐스트의 상세 정보를 반환한다. 팟캐스트 메타데이터, 에피소드 목록, 설정을 한 번에 가져온다."/>
                <arg type="i" name="podcast_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="팟캐스트 ID"/>
                </arg>
                <arg type="s" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="상세 정보 JSON 객체. {&quot;podcast&quot;: {...}, &quot;episodes&quot;: [...], &quot;settings&quot;: {...}}"/>
                </arg>
            </method>

            <method name="RefreshFeed">
                <annotation name="org.freedesktop.DBus.Description"
                    value="팟캐스트의 RSS 피드를 다시 파싱하여 새 에피소드를 DB에 추가한다. 새로 추가된 에피소드 목록만 반환한다."/>
                <arg type="i" name="podcast_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="피드를 갱신할 팟캐스트 ID"/>
                </arg>
                <arg type="s" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="새로 추가된 에피소드 목록 JSON 배열. 변경 없으면 빈 배열 []"/>
                </arg>
            </method>

            <!-- ==================== 재생 위치 ==================== -->

            <method name="SaveProgress">
                <annotation name="org.freedesktop.DBus.Description"
                    value="에피소드의 현재 재생 위치를 DB에 저장한다. 이어듣기 기능에 사용된다."/>
                <arg type="i" name="episode_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="에피소드 ID"/>
                </arg>
                <arg type="d" name="position" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="재생 위치 (초 단위, 예: 123.45)"/>
                </arg>
            </method>

            <method name="GetProgress">
                <annotation name="org.freedesktop.DBus.Description"
                    value="에피소드의 저장된 재생 위치를 반환한다. 저장된 값이 없으면 0.0을 반환한다."/>
                <arg type="i" name="episode_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="에피소드 ID"/>
                </arg>
                <arg type="d" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="저장된 재생 위치 (초 단위)"/>
                </arg>
            </method>

            <!-- ==================== 다운로드 ==================== -->

            <method name="DownloadEpisode">
                <annotation name="org.freedesktop.DBus.Description"
                    value="에피소드의 오디오 파일을 로컬에 다운로드한다. 다운로드 완료 후 로컬 파일 경로를 반환하고, DB의 local_path를 업데이트한다."/>
                <arg type="i" name="episode_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="다운로드할 에피소드 ID"/>
                </arg>
                <arg type="s" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="다운로드된 파일의 로컬 경로. 실패 시 빈 문자열"/>
                </arg>
            </method>

            <method name="GetDownloadedEpisodes">
                <annotation name="org.freedesktop.DBus.Description"
                    value="로컬에 다운로드된 모든 에피소드 목록을 반환한다."/>
                <arg type="s" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="다운로드된 에피소드 목록 JSON 배열"/>
                </arg>
            </method>

            <!-- ==================== 팟캐스트 설정 ==================== -->

            <method name="GetPodcastSettings">
                <annotation name="org.freedesktop.DBus.Description"
                    value="팟캐스트별 설정을 조회한다. 알림, 에피소드 순서, 자동 다운로드, 재생 속도 등을 포함한다."/>
                <arg type="i" name="podcast_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="팟캐스트 ID"/>
                </arg>
                <arg type="s" name="result" direction="out">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="설정 JSON 객체. {&quot;notify&quot;:0, &quot;episode_order&quot;:&quot;newest&quot;, &quot;hide_played&quot;:0, &quot;auto_download&quot;:&quot;default&quot;, &quot;remove_played&quot;:&quot;default&quot;, &quot;playback_speed&quot;:1.0}"/>
                </arg>
            </method>

            <method name="SavePodcastSettings">
                <annotation name="org.freedesktop.DBus.Description"
                    value="팟캐스트별 설정을 저장한다. 전달된 JSON 객체의 키만 업데이트된다 (UPSERT)."/>
                <arg type="i" name="podcast_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="팟캐스트 ID"/>
                </arg>
                <arg type="s" name="settings_json" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="저장할 설정 JSON 문자열. 예: {&quot;playback_speed&quot;:1.5, &quot;episode_order&quot;:&quot;oldest&quot;}"/>
                </arg>
            </method>

            <!-- ==================== 재생 컨트롤 ==================== -->

            <method name="Play">
                <annotation name="org.freedesktop.DBus.Description"
                    value="지정한 에피소드를 재생한다. PlaybackChanged 시그널이 발생한다."/>
                <arg type="i" name="episode_id" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="재생할 에피소드 ID"/>
                </arg>
            </method>

            <method name="Pause">
                <annotation name="org.freedesktop.DBus.Description"
                    value="현재 재생을 일시정지한다. PlaybackChanged 시그널이 발생한다."/>
            </method>

            <method name="PlayPause">
                <annotation name="org.freedesktop.DBus.Description"
                    value="재생/일시정지를 토글한다. 재생 중이면 일시정지, 일시정지 중이면 재생으로 전환한다. PlaybackChanged 시그널이 발생한다."/>
            </method>

            <method name="Seek">
                <annotation name="org.freedesktop.DBus.Description"
                    value="현재 재생 위치에서 지정한 초만큼 이동한다. 양수면 앞으로, 음수면 뒤로 이동한다."/>
                <arg type="d" name="offset_seconds" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="이동할 초 (양수: 앞으로, 음수: 뒤로. 예: 30.0, -15.0)"/>
                </arg>
            </method>

            <method name="SetSpeed">
                <annotation name="org.freedesktop.DBus.Description"
                    value="재생 속도를 변경한다. 지원 값: 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0"/>
                <arg type="d" name="speed" direction="in">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="재생 속도 배율 (1.0 = 기본)"/>
                </arg>
            </method>

            <!-- ==================== 재생 상태 프로퍼티 ==================== -->

            <property name="NowPlaying" type="s" access="read">
                <annotation name="org.freedesktop.DBus.Description"
                    value="현재 재생 중인 에피소드 제목. 재생 중이 아니면 빈 문자열."/>
            </property>

            <property name="PlaybackStatus" type="s" access="read">
                <annotation name="org.freedesktop.DBus.Description"
                    value="현재 재생 상태. 가능한 값: Stopped, Playing, Paused"/>
            </property>

            <property name="Position" type="d" access="read">
                <annotation name="org.freedesktop.DBus.Description"
                    value="현재 재생 위치 (초 단위)"/>
            </property>

            <property name="Speed" type="d" access="read">
                <annotation name="org.freedesktop.DBus.Description"
                    value="현재 재생 속도 배율 (기본 1.0)"/>
            </property>

            <!-- ==================== 시그널 ==================== -->

            <signal name="PlaybackChanged">
                <annotation name="org.freedesktop.DBus.Description"
                    value="재생 상태가 변경될 때 발생하는 시그널. Play, Pause, PlayPause 호출 시 자동 발생한다."/>
                <arg type="s" name="status">
                    <annotation name="org.freedesktop.DBus.Description"
                        value="변경된 재생 상태: Playing 또는 Paused"/>
                </arg>
            </signal>

        </interface>
    </node>
    """

    def __init__(self, api):
        self._api = api
        self._now_playing = ""
        self._status = "Stopped"
        self._position = 0.0
        self._speed = 1.0

    # --- 구독 관리 ---

    def GetSubscriptions(self):
        return json.dumps(self._api.get_subscriptions(), ensure_ascii=False)

    def Subscribe(self, url):
        return json.dumps(self._api.subscribe(url), ensure_ascii=False)

    def Unsubscribe(self, podcast_id):
        self._api.unsubscribe(podcast_id)

    # --- 에피소드 ---

    def GetEpisodes(self, podcast_id):
        return json.dumps(self._api.get_episodes(podcast_id), ensure_ascii=False)

    def GetAppState(self):
        return json.dumps(self._api.get_app_state(), ensure_ascii=False)

    def GetPodcastDetail(self, podcast_id):
        return json.dumps(self._api.get_podcast_detail(podcast_id), ensure_ascii=False)

    def RefreshFeed(self, podcast_id):
        return json.dumps(self._api.refresh_feed(podcast_id), ensure_ascii=False)

    # --- 재생 위치 ---

    def SaveProgress(self, episode_id, position):
        self._api.save_progress(episode_id, position)

    def GetProgress(self, episode_id):
        return self._api.get_progress(episode_id)

    # --- 다운로드 ---

    def DownloadEpisode(self, episode_id):
        return self._api.download_episode(episode_id)

    def GetDownloadedEpisodes(self):
        return json.dumps(self._api.get_downloaded_episodes(), ensure_ascii=False)

    # --- 팟캐스트 설정 ---

    def GetPodcastSettings(self, podcast_id):
        return json.dumps(self._api.get_podcast_settings(podcast_id), ensure_ascii=False)

    def SavePodcastSettings(self, podcast_id, settings_json):
        settings = json.loads(settings_json)
        self._api.save_podcast_settings(podcast_id, settings)

    # --- 재생 컨트롤 ---

    def Play(self, episode_id):
        self._status = "Playing"
        self.PlaybackChanged("Playing")

    def Pause(self):
        self._status = "Paused"
        self.PlaybackChanged("Paused")

    def PlayPause(self):
        if self._status == "Playing":
            self._status = "Paused"
        else:
            self._status = "Playing"
        self.PlaybackChanged(self._status)

    def Seek(self, offset_seconds):
        self._position += offset_seconds

    def SetSpeed(self, speed):
        self._speed = speed

    # --- D-Bus 프로퍼티 ---

    @property
    def NowPlaying(self):
        return self._now_playing

    @property
    def PlaybackStatus(self):
        return self._status

    @property
    def Position(self):
        return self._position

    @property
    def Speed(self):
        return self._speed

    # --- 시그널 (pydbus가 자동 연결) ---

    PlaybackChanged = _dbus_signal() if _dbus_signal else None

    # --- 앱 내부에서 상태 업데이트 ---

    def update_state(self, now_playing=None, status=None, position=None, speed=None):
        if now_playing is not None:
            self._now_playing = now_playing
        if status is not None:
            self._status = status
        if position is not None:
            self._position = position
        if speed is not None:
            self._speed = speed


_service_instance = None
_main_loop = None


def get_service() -> CasterpyDBusService | None:
    return _service_instance


def start_dbus_service(api):
    """별도 데몬 스레드에서 D-Bus 서비스를 시작한다."""
    global _service_instance, _main_loop

    def _run():
        global _service_instance, _main_loop
        try:
            from pydbus import SessionBus
            from gi.repository import GLib

            ctx = GLib.MainContext.new()
            ctx.push_thread_default()

            bus = SessionBus()
            _service_instance = CasterpyDBusService(api)
            bus.publish(DBUS_NAME, (DBUS_PATH, _service_instance))
            _main_loop = GLib.MainLoop.new(ctx, False)
            _main_loop.run()
        except Exception as e:
            print(f"[casterpy] D-Bus service unavailable: {e}", file=sys.stderr)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()


def stop_dbus_service():
    global _main_loop
    if _main_loop and _main_loop.is_running():
        _main_loop.quit()
