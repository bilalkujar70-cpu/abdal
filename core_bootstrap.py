import html

import os, json, re, html, shutil, tempfile, logging, zipfile, hashlib, struct, asyncio, random, string, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
import requests as rq
from pathlib import Path
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory, text_format
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, LabeledPrice
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, PreCheckoutQueryHandler, filters
import star as stars_core
import main_N6 as long_sub_core

BASE=Path(__file__).resolve().parent
METADATA=json.load(open(BASE/"metadata.json",encoding="utf-8"))

CATEGORY_MAPPING = {'قواعد اللعبة': ['GamePrepareTimeS', 'MultiRoundsEnabled', 'RoundCount', 'RoundTime', 'RoundPreparingTime', 'TeamNum', 'TeamMemberNum', 'MinNumOfMatchStart', 'AllowHangUpTime', 'EnableFreeQuit', 'DisableReconnect'], 'اللاعب والخصائص': ['MaxHP', 'MaxEP', 'StartEP', 'Damage', 'Damaged', 'MoveSpeed', 'JumpHeight', 'AutoHealing', 'UnlimitedBullet', 'UnlimitedGloowall', 'UnlimitedThrowables', 'EnableInventoryDrop'], 'نظام الإنعاش': ['HumanCanRevive', 'BotCanRevive', 'ReviveCDTime', 'ReviveRule', 'ReviveSwitch'], 'إعدادات المشاهدة': ['EnableDeathObserve', 'ObserverModeEnable', 'ObserverMode', 'UGCObserverCameraMode'], 'الاقتصاد': ['EnableTotalToken', 'EcoRoundMoney', 'EcoKillMoney', 'EcoWinMoney', 'CoinHudShow', 'EnableUGCToken'], 'المنطقة الآمنة (الزون)': ['SafeZoneEnabled', 'SafeZoneSize', 'SafeZoneStartTime', 'SafeZoneDamage', 'SafeZoneShrinkTime'], 'إعدادات الكاميرا': ['CameraType', 'CameraFov', 'CameraPitch', 'CameraYaw', 'CameraDistance', 'CameraOffset', 'CameraProjectionMode', 'CameraBlockMode', 'TwoDimensionCamEnableZAxis', 'CameraViewingAngleRestrictionType'], 'المهارات والسكنات': ['EnableActiveSkill', 'EnablePassiveSkill', 'PetEnable', 'PetSkillEnable', 'EnableWeaponSkinProperty', 'EnableWeaponSkillProperty', 'EnablePveWeaponSkinProperty'], 'قواعد المباراة': ['RecommendStartGameNumber', 'EnableQuickStartMatch', 'GameStartTimeS', 'EnableHalfwayJoin', 'HalfwayJoinNumberLimit', 'HalfwayJoinNumber', 'EnableHalfwayJoinEffectTime', 'HalfwayJoinEffectTime'], 'إعدادات متقدمة': ['EnableMiniMapV2', 'DisableDepthMap', 'EnableRuntimeDynamicNavMesh', 'EnableEnergySavingMode', 'IsDownFPPResource', 'UGCIsShowSocialChooseBox', 'EnableInternalWorkflowLogic', 'EnableAOIFilter', 'IsHoudiniUsed', 'DisableEnemyFootstepVibrate', 'IsAIGenUsed', 'MorphModeDisableTemplate']}
TRANSLATIONS = {
    'GamePrepareTimeS':'وقت تجهيز المباراة (ثانية)', 'MultiRoundsEnabled':'تفعيل تعدد الجولات', 'RoundCount':'عدد الجولات', 'RoundTime':'وقت الجولة', 'RoundPreparingTime':'وقت تجهيز الجولة', 'TeamNum':'عدد الفرق', 'TeamMemberNum':'عدد أعضاء الفريق', 'MinNumOfMatchStart':'الحد الأدنى لبدء المباراة', 'AllowHangUpTime':'وقت السماح بالتعليق', 'EnableFreeQuit':'السماح بالخروج الحر', 'DisableReconnect':'تعطيل إعادة الاتصال',
    'MaxHP':'الصحة القصوى', 'MaxEP':'الطاقة القصوى (EP)', 'StartEP':'الطاقة عند البداية', 'Damage':'قوة الضرر', 'Damaged':'الضرر المستلم', 'MoveSpeed':'سرعة الحركة', 'JumpHeight':'ارتفاع القفز', 'AutoHealing':'الشفاء التلقائي', 'UnlimitedBullet':'ذخيرة لا نهائية', 'UnlimitedGloowall':'جدار ثلجي لا نهائي', 'UnlimitedThrowables':'رميات لا نهائية', 'EnableInventoryDrop':'تفعيل إسقاط الحقيبة',
    'HumanCanRevive':'السماح للاعب بالإنعاش', 'BotCanRevive':'السماح للبوت بالإنعاش', 'ReviveCDTime':'وقت انتظار الإنعاش', 'ReviveRule':'قواعد الإنعاش', 'ReviveSwitch':'تفعيل نظام الإنعاش',
    'EnableDeathObserve':'تفعيل مشاهدة الموت', 'ObserverModeEnable':'تفعيل وضع المشاهدة', 'ObserverMode':'وضع المشاهدة', 'UGCObserverCameraMode':'وضع كاميرا المشاهدة',
    'EnableTotalToken':'تفعيل إجمالي العملات', 'EcoRoundMoney':'عملات الجولة', 'EcoKillMoney':'عملات القتل', 'EcoWinMoney':'عملات الفوز', 'CoinHudShow':'إظهار العملات على الشاشة', 'EnableUGCToken':'تفعيل عملات UGC',
    'SafeZoneEnabled':'تفعيل المنطقة الآمنة', 'SafeZoneSize':'حجم المنطقة الآمنة', 'SafeZoneStartTime':'وقت بدء المنطقة الآمنة', 'SafeZoneDamage':'ضرر المنطقة الآمنة', 'SafeZoneShrinkTime':'وقت انكماش المنطقة الآمنة',
    'CameraType':'نوع الكاميرا', 'CameraFov':'زاوية رؤية الكاميرا', 'CameraPitch':'ميل الكاميرا', 'CameraYaw':'دوران الكاميرا', 'CameraDistance':'مسافة الكاميرا', 'CameraOffset':'إزاحة الكاميرا', 'CameraProjectionMode':'وضع إسقاط الكاميرا', 'CameraBlockMode':'وضع حجب الكاميرا', 'TwoDimensionCamEnableZAxis':'تفعيل محور Z للكاميرا ثنائية الأبعاد', 'CameraViewingAngleRestrictionType':'نوع تقييد زاوية الرؤية',
    'EnableActiveSkill':'تفعيل المهارات النشطة', 'EnablePassiveSkill':'تفعيل المهارات السلبية', 'PetEnable':'تفعيل الحيوانات الأليفة', 'PetSkillEnable':'تفعيل مهارات الحيوانات الأليفة', 'EnableWeaponSkinProperty':'تفعيل خصائص سكن السلاح', 'EnableWeaponSkillProperty':'تفعيل مهارات السلاح', 'EnablePveWeaponSkinProperty':'تفعيل خصائص سكن سلاح PVE',
    'RecommendStartGameNumber':'رقم بدء المباراة المقترح', 'EnableQuickStartMatch':'تفعيل بدء المباراة السريع', 'GameStartTimeS':'وقت بدء المباراة (ثانية)', 'EnableHalfwayJoin':'تفعيل الانضمام أثناء المباراة', 'HalfwayJoinNumberLimit':'حد عدد المنضمين أثناء المباراة', 'HalfwayJoinNumber':'عدد المنضمين أثناء المباراة', 'EnableHalfwayJoinEffectTime':'تفعيل مدة تأثير الانضمام', 'HalfwayJoinEffectTime':'مدة تأثير الانضمام',
    'EnableMiniMapV2':'تفعيل الخريطة المصغرة', 'DisableDepthMap':'تعطيل خريطة العمق', 'EnableRuntimeDynamicNavMesh':'تفعيل الملاحة الديناميكية', 'EnableEnergySavingMode':'تفعيل وضع توفير الطاقة', 'IsDownFPPResource':'تحميل موارد منظور الشخص الأول', 'UGCIsShowSocialChooseBox':'إظهار مربع الاختيار الاجتماعي', 'EnableInternalWorkflowLogic':'تفعيل منطق سير العمل الداخلي', 'EnableAOIFilter':'تفعيل فلتر AOI', 'IsHoudiniUsed':'تفعيل Houdini', 'DisableEnemyFootstepVibrate':'تعطيل اهتزاز خطوات العدو', 'IsAIGenUsed':'تفعيل توليد الذكاء الاصطناعي', 'MorphModeDisableTemplate':'تعطيل قالب وضع التحول'
}

def build_proto():
    from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
    fd = descriptor_pb2.FileDescriptorProto()
    fd.name = "ugc.proto"
    fd.syntax = "proto3"

    def msg(name, fields):
        m = fd.message_type.add()
        m.name = name
        for num, fname, ftype, label, type_name in fields:
            f = m.field.add()
            f.number = num
            f.name = fname
            f.type = ftype
            f.label = label
            if type_name:
                f.type_name = type_name
        return m

    L_OPT = descriptor_pb2.FieldDescriptorProto.LABEL_OPTIONAL
    T_BYTES = descriptor_pb2.FieldDescriptorProto.TYPE_BYTES
    T_UINT64 = descriptor_pb2.FieldDescriptorProto.TYPE_UINT64
    T_INT32 = descriptor_pb2.FieldDescriptorProto.TYPE_INT32
    T_BOOL = descriptor_pb2.FieldDescriptorProto.TYPE_BOOL
    T_FLOAT = descriptor_pb2.FieldDescriptorProto.TYPE_FLOAT
    T_MSG = descriptor_pb2.FieldDescriptorProto.TYPE_MESSAGE
    L_REP = descriptor_pb2.FieldDescriptorProto.LABEL_REPEATED

    msg("Settings", [
        (1,"id",T_INT32,L_OPT,None),
        (2,"enable",T_BOOL,L_OPT,None),
        (3,"value",T_INT32,L_OPT,None),
        (4,"ratio",T_FLOAT,L_OPT,None),
    ])
    msg("SettingsWrapper", [
        (1,"settings",T_MSG,L_REP,".Settings"),
    ])
    msg("Root", [
        (1,"settings",T_MSG,L_REP,".SettingsWrapper"),
        (3,"version",T_INT32,L_OPT,None),
    ])
    msg("UGCProjectData", [
        (1,"graph_editor_project",T_BYTES,L_OPT,None),
        (2,"workflow_editor_project",T_BYTES,L_OPT,None),
        (3,"entity_editor_project",T_BYTES,L_OPT,None),
        (4,"hud_editor_project",T_BYTES,L_OPT,None),
        (5,"map_editor_project",T_BYTES,L_OPT,None),
        (6,"ShahGCreator",T_MSG,L_OPT,".Root"),
        (7,"author_uid",T_UINT64,L_OPT,None),
        (8,"custom_resources_package",T_BYTES,L_OPT,None),
        (9,"timeline_editor_project",T_BYTES,L_OPT,None),
        (10,"user_custom_event_editor_project",T_BYTES,L_OPT,None),
        (999,"compatible_version",T_INT32,L_OPT,None),
        (1000,"public_version",T_INT32,L_OPT,None),
    ])
    pool=descriptor_pool.DescriptorPool()
    pool.Add(fd)
    descriptor = pool.FindMessageTypeByName("UGCProjectData")

    # Compatible with old and new protobuf releases used by hosting platforms.
    # Newer protobuf exposes the module-level GetMessageClass(), while older
    # releases expose GetPrototype() through MessageFactory.
    get_message_class = getattr(message_factory, "GetMessageClass", None)
    if get_message_class is not None:
        return get_message_class(descriptor)

    factory = message_factory.MessageFactory(pool)
    get_prototype = getattr(factory, "GetPrototype", None)
    if get_prototype is not None:
        return get_prototype(descriptor)

    # Final compatibility path for releases exposing GetMessageClass on the
    # MessageFactory instance.
    factory_get_message_class = getattr(factory, "GetMessageClass", None)
    if factory_get_message_class is not None:
        return factory_get_message_class(descriptor)

    raise RuntimeError(
        "Unsupported protobuf version: no compatible dynamic message factory was found."
    )

UGC=build_proto()

SESSIONS={}
REPORTS={}
ADMIN_ID=7270942727

