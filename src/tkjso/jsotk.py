import tkinter as tk
import copy
from tkjso.jsoflds import JsoPtr, JsoDict, ErrPtr, JsoFld, Jso
from tkjso.tkjsotable import Table
from tkjso.guifld import GuiFld
from tkjso import tkflds
from tkjso.jso import jsoWalk
from tkjso.fld import Fld


class JsoTkTable():

    def __init__(self,
                 jso: Jso,
                 ptr: JsoPtr,
                 jsoDicts: dict[str, JsoDict],
                 win: tk.Toplevel,
                 frame: tk.Frame):
        self.jso = copy.deepcopy(jso)
        self.jsoOld = jso
        self.ptr = ptr
        self.jsoTable = ptr.getRows(self.jso)
        self.jsoDict = jsoDicts[ptr.lastDict.jId]
        self.jId = ptr.lastDict.jId
        self.jsoDicts = jsoDicts
        self.foreignFlds: list[JsoFld] = list()
        guiFlds: list[GuiFld] = list()
        keygf = None
        maxKeyl = -1
        for jsoFld in self.jsoDict.allFlds.values():
            maxl = 0
            for key, row in self.jsoTable.items():
                if maxKeyl < len(key):
                    maxKeyl = len(key)
                lenght = -1
                if jsoFld.jId in row:
                    lenght = len(jsoFld.fld.toStr(row[jsoFld.jId]))
                if lenght > maxl:
                    maxl = lenght
            ftype = tkflds.FldEntry
            if jsoFld.fld.fType is bool:
                ftype = tkflds.FldBool
            elif jsoFld.fld.isDom:
                ftype = tkflds.FldOpt
            elif jsoFld.foreignTab is not None:
                ftype = tkflds.FldOpt
                self.foreignFlds.append(jsoFld)

            gf = GuiFld(jsoFld, maxl, maxl, ftype)
            guiFlds.append(gf)
        if self.jsoDict.keyFld.foreignTab is None:
            keygf = GuiFld(self.jsoDict.keyFld,
                           maxKeyl, maxKeyl, tkflds.FldEntry)
        else:
            keygf = GuiFld(self.jsoDict.keyFld,
                           maxKeyl, maxKeyl, tkflds.FldOpt)
            self.foreignFlds.append(self.jsoDict.keyFld)
        for jId, jsoSubDict in self.jsoDict.allDicts.items():
            if jsoSubDict.isTab:
                subFld = Fld(jsoSubDict.jId,
                             jsoSubDict.header,
                             jsoSubDict.shortHeader,
                             dict
                             )
                subgf = GuiFld(subFld, 0, 0,
                               tkflds.FldLabel, isVis=False, defaultVal={})
                guiFlds.append(subgf)

        guiFlds.insert(0, keygf)
        self.tkTab = Table(win, frame, keygf, guiFlds,
                           saveFn=self.save,
                           reloadFn=self.reload)
        self.tkTab.bindAllVisFields("<ButtonRelease-1>", self.clickFldCb)
        self.tkTab.show(self.jsoTable)  # Peels of object fields

        for f in self.foreignFlds:
            foreignTabPtr = JsoPtr([self.ptr.root, f.foreignTab])
            foreignTab = foreignTabPtr.getRows(self.jso)
            fldsxJso = {f.fld.jId: foreignTab}
            self.tkTab.setForeignFldsJso(fldsxJso)

    def getTab(self) -> Table:
        return self.tkTab

    def clickFldCb(self, key, fld, event):
        print(f"Fld:{fld.jId} row: {key}")

    def reload(self):
        self.tkTab.show(self.jsoTable)

    def validateGui(self) -> bool:
        isOk = self.tkTab.validate()
        return isOk

    def validateJso(self):
        newTab = self.tkTab.get()
        self.ptr.setRows(self.jso, newTab)
        errList: list[ErrPtr] = list()
        ptrs, errPtr = jsoWalk(self.jso, self.jsoDicts, self.root)
        if errPtr is None:
            for ptr in ptrs:
                errs = self.jsoDicts[ptr.lastDict.jId].validate(self.jso, ptr)
                errList.extend(errs)
        else:
            errList.append(errPtr)

        errNo = len(errList)
        self.ptr.setRows(self.jso, self.jsoTable)
        if errNo != 0:
            isOk = False

        return isOk

    def save(self):
        if self.validateGui() and self.validateJso():
            datm = self.tkTab.get()
            self.jsoTable = datm
            self.ptr.setRows(self.jso, datm)
            self.jsoOld = copy.deepcopy(self.jso)


def createJsonTkForm(jso: Jso,
                     ptr: JsoPtr,
                     jsodicts: dict[str, JsoDict]) -> tk.Frame:
    pass
