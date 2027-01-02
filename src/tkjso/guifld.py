import tkinter as tk

from tkjso import empty
from tkjso import tkflds as tkf
from tkjso.fld import Fld
from tkjso.jsoflds import JsoDict, JsoFld


class GuiFld:
    """
    The the class is defined to create a tk gui fld label, entry, options ...
    The width is currently used for content space on an form.
    the width is not used for header on a table None is used.
    The tbWidth is used for input flds on a table. No input fields
    get None, no need for space to enter or select something. It only
    have value if a field is used for both table and form. Boolean
    does not width.
    """
    def __init__(self,
                 fld: Fld | JsoFld,
                 width: int,  # Content width Maybe on Fld
                 tbWidth: int,  # Mayby on fld
                 fldClass,
                 isVis: bool = True,
                 defaultVal=None,
                 isDisable: bool = False,
                 isJson: bool = True,
                 linkDef: tkf.GuiFldLink | None = None,
                 empty: int = empty.ok,
                 isMan: bool = True,
                 isKey: bool = False,
                 foreignTab: JsoDict = None,
                 options: list | None = None
                 ):
        if isinstance(fld, Fld):
            self.jsoFld: jsoFld = None
            self.fld = fld
            self.empty = empty
            self.isMan = isMan
            self.isKey = isKey
            self.foreignTab = foreignTab
        else:
            jsoFld: JsoFld = fld
            self.jsoFld = jsoFld
            self.fld = jsoFld.fld
            self.empty = jsoFld.empty
            self.isMan = jsoFld.isMan
            self.isKey = jsoFld.isKey
            self.foreignTab = jsoFld.foreignTab

        self.width = width
        self.tbWidth = tbWidth

        self.fldClass = fldClass
        self.isVis = isVis
        self.defaultVal = defaultVal
        self.isJson = isJson
        self.isDisable = isDisable
        self.linkDef = linkDef
        self.options = options

    def __eq__(self, o):
        res = o is self
        return res

    def cp(self):
        fld = self.fld
        if self.jsoFld is not None:
            fld = self.jsoFld
        res = GuiFld(fld,
                     self.width,
                     self.tbWidth,
                     self.fldClass,
                     isVis=self.isVis,
                     linkDef=self.linkDef,
                     defaultVal=self.defaultVal,
                     empty=self.empty,
                     isMan=self.isMan,
                     isJson=self.isJson,
                     isDisable=self.isDisable,
                     isKey=self.isKey,
                     foreignTab=self.foreignTab,
                     options=self.options)

        return res

    def createFld(self, parent: tk.Frame,
                  isTab=False, noCap=False) -> tkf.TkFld:
        noCap = noCap
        width = self.width
        if isTab:
            noCap = True
            width = None
            lins = [tkf.FldEntry, tkf.FldOpt]
            if self.fldClass in lins:
                width = self.tbWidth

        tkFld = None
        if self.fldClass == tkf.FldLabel:
            tkFld = tkf.FldLabel(parent,
                                 self.fld,
                                 width,
                                 noCap=noCap,
                                 empty=self.empty,
                                 isMan=self.isMan,
                                 isJson=self.isJson,
                                 default=self.defaultVal,
                                 linkDef=self.linkDef,
                                 isKey=self.isKey)
        elif self.fldClass == tkf.FldEntry:
            tkFld = tkf.FldEntry(parent,
                                 self.fld,
                                 width,
                                 noCap=noCap,
                                 empty=self.empty,
                                 isMan=self.isMan,
                                 isJson=self.isJson,
                                 default=self.defaultVal,
                                 isDisable=self.isDisable,
                                 linkDef=self.linkDef,
                                 isKey=self.isKey)
        elif self.fldClass == tkf.FldOpt:
            options = self.fld.options
            if self.options is not None:
                options = self.options

            tkFld = tkf.FldOpt(parent,
                               self.fld,
                               width,
                               options,
                               self.defaultVal,
                               noCap=noCap,
                               isJson=self.isJson,
                               linkDef=self.linkDef,
                               isKey=self.isKey
                               )
        elif self.fldClass == tkf.FldBool:
            tkFld = tkf.FldBool(parent,
                                self.fld,
                                default=self.defaultVal,
                                noCap=noCap,
                                isJson=self.isJson,
                                linkDef=self.linkDef,
                                isDisable=self.isDisable)
        if not self.isVis:
            tkFld.setVis(False)

        return tkFld
